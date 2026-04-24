"""main.py - Entry point for the arbitrage bot."""

import asyncio
import logging
import sys
from decimal import Decimal

from .config import (
    API_KEY, SECRET_KEY, PAPER_MODE, SYMBOLS_TO_MONITOR,
    LOG_LEVEL, LOG_FILE, MAX_POSITION_XRP, STALE_FEED_THRESHOLD_MS
)
from .async_logger import AsyncTradeLogger
from .order_book_cache import OrderBookCache
from .websocket_manager import MEXCWebSocketManager
from .strategy_engine import StrategyEngine
from .trade_executor import TradeExecutor
from .mexc_api_client import MEXCAPIClient
from .profit_transfer_manager import ProfitTransferManager
from .health_check import HealthChecker
from .listenkey_manager import MEXCListenKeyManager

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    filename=LOG_FILE if LOG_FILE else None,
    filemode="a"
)
console = logging.StreamHandler()
console.setLevel(logging.INFO)
logging.getLogger().addHandler(console)

async def main():
    # Validate API keys if live mode
    if not PAPER_MODE and (not API_KEY or not SECRET_KEY):
        logging.error("API keys required for live trading")
        sys.exit(1)

    # Queues
    book_queue = asyncio.Queue(maxsize=1000)
    trade_queue = asyncio.Queue(maxsize=100)

    # Components
    order_cache = OrderBookCache()
    async_logger = AsyncTradeLogger()
    api_client = MEXCAPIClient(API_KEY, SECRET_KEY)
    listenkey_mgr = MEXCListenKeyManager(api_client)
    profit_manager = ProfitTransferManager(api_client, async_logger)
    executor = TradeExecutor(async_logger, api_client, profit_manager)
    strategy = StrategyEngine(order_cache, trade_queue)
    
    # start keepalive
    await listenkey_mgr.start()  

    # WebSocket callback
    async def on_snapshot(symbol: str, bid: Decimal, ask: Decimal):
        await order_cache.update(symbol, bid, ask)
        # Also push raw snapshot to book_queue if needed by other components
        await book_queue.put((symbol, bid, ask))

    ws_manager = MEXCWebSocketManager(SYMBOLS_TO_MONITOR, on_snapshot)

    # Health checker
    health = HealthChecker(book_queue, trade_queue)

    # Start background tasks
    await async_logger.start()
    ws_task = asyncio.create_task(ws_manager.start())
    transfer_task = asyncio.create_task(profit_manager.run_transfer_scheduler(3600))
    health_task = asyncio.create_task(health.run())

    # Strategy loop: periodically check for opportunities
    async def strategy_loop():
        while True:
            await strategy.check_opportunities()
            await asyncio.sleep(0.01)  # small delay to avoid busy loop

    strategy_task = asyncio.create_task(strategy_loop())

    # Execution loop: process trade_queue
    async def execution_loop():
        while True:
            opp = await trade_queue.get()
            await executor.execute(opp)

    exec_task = asyncio.create_task(execution_loop())

    # Wait for shutdown signal (Ctrl+C)
    try:
        await asyncio.gather(ws_task, strategy_task, exec_task, transfer_task, health_task)
    except KeyboardInterrupt:
        logging.info("Shutting down...")
        await ws_manager.stop()
        await async_logger.stop()
        await api_client.close_session()
        # Cancel all tasks
        for t in [ws_task, strategy_task, exec_task, transfer_task, health_task]:
            t.cancel()
        await asyncio.gather(*[t for t in [ws_task, strategy_task, exec_task, transfer_task, health_task]], return_exceptions=True)

if __name__ == "__main__":
    asyncio.run(main())