"""order_book_cache.py - Fast, asyncio-safe order book cache."""

from decimal import Decimal
from typing import Dict, Optional
import asyncio
from collections import defaultdict

class OrderBookCache:
    def __init__(self):
        self._books: Dict[str, Dict[str, Decimal]] = defaultdict(lambda: {"bid": Decimal("0"), "ask": Decimal("0")})
        self._lock = asyncio.Lock()

    async def update(self, symbol: str, bid: Decimal, ask: Decimal):
        async with self._lock:
            self._books[symbol]["bid"] = bid
            self._books[symbol]["ask"] = ask

    async def get(self, symbol: str) -> Optional[Dict[str, Decimal]]:
        async with self._lock:
            if symbol in self._books:
                return self._books[symbol].copy()
            return None

    async def get_bid(self, symbol: str) -> Decimal:
        async with self._lock:
            return self._books[symbol]["bid"]

    async def get_ask(self, symbol: str) -> Decimal:
        async with self._lock:
            return self._books[symbol]["ask"]

    async def is_valid(self, symbol: str) -> bool:
        async with self._lock:
            bid = self._books[symbol]["bid"]
            ask = self._books[symbol]["ask"]
            return bid > 0 and ask > 0 and bid < ask