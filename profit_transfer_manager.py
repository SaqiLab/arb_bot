"""profit_transfer_manager.py - Manages tax reserves and periodic transfers."""

import asyncio
from decimal import Decimal
from typing import Dict
from datetime import datetime
import logging

from .config import TAX_RATE, MIN_TRANSFER_AMOUNTS, TAX_RESERVE_ADDRESS
from .async_logger import AsyncTradeLogger
from .mexc_api_client import MEXCAPIClient

class ProfitTransferManager:
    def __init__(self, api_client: MEXCAPIClient, logger: AsyncTradeLogger):
        self.api_client = api_client
        self.logger = logger
        self.pending: Dict[str, Decimal] = {"USDT": Decimal("0"), "XRP": Decimal("0"), "BTC": Decimal("0"), "ETH": Decimal("0")}
        self.tax_rate = TAX_RATE

    async def add_profit_to_reserve(self, asset: str, profit_amount: Decimal, cycle_id: str):
        tax = profit_amount * self.tax_rate
        self.pending[asset] += tax
        logging.info(f"Added {tax:.8f} {asset} to tax reserve (cycle {cycle_id})")
        # Log tax event (optional)
        await self.logger.log({
            "timestamp_utc": datetime.utcnow().isoformat(),
            "exchange": "MEXC",
            "symbol": f"{asset}TAX",
            "side": "RESERVE",
            "quantity_base": str(tax),
            "cycle_id": cycle_id,
            "strategy_name": "tax_reserve",
            "paper_or_live": "paper",
            # other fields can be empty
        })

    async def execute_transfers(self):
        for asset, amount in list(self.pending.items()):
            min_amount = MIN_TRANSFER_AMOUNTS.get(asset, Decimal("0"))
            if amount >= min_amount:
                logging.info(f"Transferring {amount:.8f} {asset} to {TAX_RESERVE_ADDRESS}")
                # Simulate transfer (replace with real API call)
                self.pending[asset] = Decimal("0")
                # Log transfer
                await self.logger.log({
                    "timestamp_utc": datetime.utcnow().isoformat(),
                    "exchange": "MEXC",
                    "symbol": f"{asset}TAX",
                    "side": "TRANSFER",
                    "quantity_base": str(amount),
                    "strategy_name": "tax_transfer",
                    "paper_or_live": "paper",
                })

    async def run_transfer_scheduler(self, interval_seconds: int = 3600):
        while True:
            await asyncio.sleep(interval_seconds)
            await self.execute_transfers()