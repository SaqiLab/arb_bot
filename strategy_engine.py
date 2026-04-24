"""strategy_engine.py - Detects arbitrage opportunities."""

import asyncio
from decimal import Decimal
from typing import List, Tuple, Dict, Any
import logging

from .config import PROFIT_THRESHOLD, TRADING_FEE_RATE, TRIANGLES
from .order_book_cache import OrderBookCache

class StrategyEngine:
    def __init__(self, order_book_cache: OrderBookCache, trade_queue: asyncio.Queue):
        self.cache = order_book_cache
        self.trade_queue = trade_queue
        self.triangles = TRIANGLES

    async def check_opportunities(self):
        """Iterate over all triangles and push profitable ones to trade queue."""
        for triangle in self.triangles:
            profit_factor = await self._calculate_profit_factor(triangle)
            if profit_factor and profit_factor > PROFIT_THRESHOLD:
                # Fetch latest prices for logging
                prices = {}
                valid = True
                for sym in triangle:
                    bid = await self.cache.get_bid(sym)
                    ask = await self.cache.get_ask(sym)
                    if bid == 0 or ask == 0:
                        valid = False
                        break
                    prices[sym] = {"bid": bid, "ask": ask}
                if not valid:
                    continue

                logging.info(f"Opportunity! Triangle: {triangle}, Profit factor: {profit_factor:.6f}")
                await self.trade_queue.put({
                    "triangle": triangle,
                    "profit_factor": profit_factor,
                    "prices": prices,
                })

    async def _calculate_profit_factor(self, triangle: Tuple[str, str, str]) -> Decimal:
        """Return profit factor (final XRP / 1 XRP) after fees, or None if insufficient data."""
        pair1, pair2, pair3 = triangle
        bid1 = await self.cache.get_bid(pair1)   # XRP -> BTC
        bid2 = await self.cache.get_bid(pair2)   # BTC -> USDT
        ask3 = await self.cache.get_ask(pair3)   # USDT -> XRP

        if bid1 == 0 or bid2 == 0 or ask3 == 0:
            return Decimal("0")

        # Gross: start with 1 XRP
        btc = bid1
        usdt = btc * bid2
        final_xrp = usdt / ask3

        # Apply fees on three legs
        fee_multiplier = (Decimal("1") - TRADING_FEE_RATE) ** 3
        return final_xrp * fee_multiplier