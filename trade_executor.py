"""trade_executor.py - Executes arbitrage opportunities (paper or live)."""

import asyncio
import uuid
from decimal import Decimal
from datetime import datetime
import logging

from .config import PAPER_MODE, MAX_POSITION_XRP, TAX_RATE, TAX_RESERVE_ADDRESS, INITIAL_XRP_SEED
from .trade_event_schema import TradeEvent
from .async_logger import AsyncTradeLogger
from .profit_transfer_manager import ProfitTransferManager
from .mexc_api_client import MEXCAPIClient

class TradeExecutor:
    def __init__(self, logger: AsyncTradeLogger, api_client: MEXCAPIClient, profit_manager: ProfitTransferManager):
        self.logger = logger
        self.api_client = api_client
        self.profit_manager = profit_manager
        self.paper_mode = PAPER_MODE
        self.current_xrp_balance = INITIAL_XRP_SEED  # only for paper trading

    async def execute(self, opportunity: dict):
        triangle = opportunity["triangle"]
        profit_factor = opportunity["profit_factor"]
        prices = opportunity["prices"]
        cycle_id = str(uuid.uuid4())

        logging.info(f"Executing arbitrage cycle {cycle_id}, profit factor {profit_factor:.6f}")

        if self.paper_mode:
            await self._execute_paper(triangle, prices, cycle_id)
        else:
            await self._execute_live(triangle, prices, cycle_id)

    async def _execute_paper(self, triangle, prices, cycle_id):
        """Simulate trades, update balance, log each leg."""
        # Leg 1: Sell XRP for BTC
        amount_xrp = self.current_xrp_balance  # use all XRP
        price_bid_xrpbtc = prices[triangle[0]]["bid"]
        btc_received = amount_xrp * price_bid_xrpbtc
        await self._log_leg(cycle_id, 1, triangle[0], "SELL", amount_xrp, price_bid_xrpbtc, btc_received, Decimal("0"))

        # Leg 2: Sell BTC for USDT
        price_bid_btcusdt = prices[triangle[1]]["bid"]
        usdt_received = btc_received * price_bid_btcusdt
        await self._log_leg(cycle_id, 2, triangle[1], "SELL", btc_received, price_bid_btcusdt, usdt_received, Decimal("0"))

        # Leg 3: Buy XRP with USDT
        price_ask_xrpusdt = prices[triangle[2]]["ask"]
        final_xrp = usdt_received / price_ask_xrpusdt
        await self._log_leg(cycle_id, 3, triangle[2], "BUY", final_xrp, price_ask_xrpusdt, usdt_received, Decimal("0"))

        # Profit calculation
        profit_xrp = final_xrp - self.current_xrp_balance
        if profit_xrp > 0:
            tax = profit_xrp * TAX_RATE
            reinvest = profit_xrp - tax
            self.current_xrp_balance += reinvest
            await self.profit_manager.add_profit_to_reserve("XRP", profit_xrp, cycle_id)
            logging.info(f"Paper trade profit: {profit_xrp:.4f} XRP, reinvested: {reinvest:.4f}, tax reserved: {tax:.4f}")
        else:
            logging.info(f"Paper trade no profit: {profit_xrp:.4f} XRP")

    async def _log_leg(self, cycle_id, leg_index, symbol, side, quantity, price, notional, fee):
        """Helper to create and log a TradeEvent."""
        base, quote = symbol[:3], symbol[3:]  # crude split; improve if needed
        event = TradeEvent(
            timestamp_utc=datetime.utcnow(),
            exchange="MEXC",
            symbol=symbol,
            base_asset=base,
            quote_asset=quote,
            side=side,
            quantity_base=quantity,
            execution_price=price,
            notional_quote=notional,
            fee_amount=fee,
            fee_asset=quote,
            fee_in_quote_value=fee,
            cycle_id=cycle_id,
            leg_index=leg_index,
            strategy_name="triangular_xrp",
            paper_or_live="paper" if self.paper_mode else "live"
        )
        await self.logger.log(event.to_dict())

    async def _execute_live(self, triangle, prices, cycle_id):
        """Live order placement (placeholder – implement with actual order logic)."""
        logging.warning("Live execution not fully implemented – place your order logic here.")
        # Example: check balance, place limit orders, monitor fills, handle errors.
        # For production, implement proper order management with retries and partial fill handling.
        pass