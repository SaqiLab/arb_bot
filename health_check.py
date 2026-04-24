"""health_check.py - Monitors queues and WebSocket health."""

import asyncio
import logging

class HealthChecker:
    def __init__(self, book_queue: asyncio.Queue, trade_queue: asyncio.Queue, interval: int = 30):
        self.book_queue = book_queue
        self.trade_queue = trade_queue
        self.interval = interval

    async def run(self):
        while True:
            await asyncio.sleep(self.interval)
            logging.info(f"Health: book_qsize={self.book_queue.qsize()}, trade_qsize={self.trade_queue.qsize()}")