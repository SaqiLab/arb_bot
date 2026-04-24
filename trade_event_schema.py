"""trade_event_schema.py - Data classes for trade events."""

from dataclasses import dataclass, field
from decimal import Decimal
from datetime import datetime
import uuid
from typing import Optional

@dataclass
class TradeEvent:
    """Single leg of an arbitrage trade, ready for logging and tax reporting."""
    timestamp_utc: datetime
    exchange: str
    symbol: str
    base_asset: str
    quote_asset: str
    side: str          # "BUY" or "SELL"
    quantity_base: Decimal
    execution_price: Decimal
    notional_quote: Decimal
    fee_amount: Decimal
    fee_asset: str
    fee_in_quote_value: Decimal
    cycle_id: str
    leg_index: int
    strategy_name: str
    paper_or_live: str   # "paper" or "live"
    trade_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> dict:
        d = self.__dict__.copy()
        d["timestamp_utc"] = self.timestamp_utc.isoformat()
        # Convert Decimals to strings
        for k, v in d.items():
            if isinstance(v, Decimal):
                d[k] = str(v)
        return d