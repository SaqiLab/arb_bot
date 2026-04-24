"""async_logger.py - Asynchronous, non-blocking logger for trade events."""

import asyncio
import csv
import os
import json
from datetime import datetime
from decimal import Decimal
from typing import Dict, Any, Optional
import logging

class AsyncTradeLogger:
    """Background logger that writes batches to CSV and optional JSON log file."""

    def __init__(self, log_dir: str = "./trade_logs", flush_interval: float = 1.0, batch_size: int = 100):
        self.log_dir = log_dir
        self.flush_interval = flush_interval
        self.batch_size = batch_size
        os.makedirs(log_dir, exist_ok=True)

        self._queue: asyncio.Queue = asyncio.Queue(maxsize=10000)
        self._buffer: list[str] = []
        self._stop_event = asyncio.Event()
        self._task: Optional[asyncio.Task] = None

        # CSV fieldnames (matches trade_event_schema)
        self.fieldnames = [
            "timestamp_utc", "exchange", "symbol", "base_asset", "quote_asset",
            "side", "quantity_base", "execution_price", "notional_quote",
            "fee_amount", "fee_asset", "fee_in_quote_value",
            "cycle_id", "leg_index", "strategy_name", "paper_or_live"
        ]

        self._current_log_file = None
        self._file_handle = None
        self._csv_writer = None

    async def start(self):
        """Start the background logger coroutine."""
        self._stop_event.clear()
        self._task = asyncio.create_task(self._run())

    async def stop(self):
        """Stop logger and flush remaining entries."""
        self._stop_event.set()
        if self._task:
            await self._task
        await self._flush_buffer()

    async def log(self, event: Dict[str, Any]):
        """Enqueue a log event (non-blocking)."""
        # Convert Decimal to string for CSV safety
        event = {k: str(v) if isinstance(v, Decimal) else v for k, v in event.items()}
        await self._queue.put(event)

    async def _run(self):
        last_flush = asyncio.get_event_loop().time()
        while not self._stop_event.is_set():
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=0.5)
                self._buffer.append(self._format_csv_row(event))
                if len(self._buffer) >= self.batch_size:
                    await self._flush_buffer()
            except asyncio.TimeoutError:
                now = asyncio.get_event_loop().time()
                if now - last_flush >= self.flush_interval and self._buffer:
                    await self._flush_buffer()
                    last_flush = now
            except Exception as e:
                logging.error(f"AsyncLogger error: {e}")

    def _format_csv_row(self, event: Dict[str, Any]) -> str:
        """Convert event dict to a CSV row string."""
        row = [event.get(field, "") for field in self.fieldnames]
        # Simple quoting for fields that contain commas or quotes
        quoted = []
        for v in row:
            sv = str(v)
            if ',' in sv or '"' in sv:
                sv = '"' + sv.replace('"', '""') + '"'
            quoted.append(sv)
        return ",".join(quoted)

    async def _ensure_file_open(self):
        today_str = datetime.utcnow().strftime("%Y%m%d")
        new_path = os.path.join(self.log_dir, f"trade_log_{today_str}.csv")
        if self._current_log_file != new_path:
            if self._file_handle:
                self._file_handle.close()
            self._current_log_file = new_path
            file_exists = os.path.exists(new_path)
            self._file_handle = open(new_path, "a", newline="", encoding="utf-8")
            if not file_exists or os.path.getsize(new_path) == 0:
                self._file_handle.write(",".join(self.fieldnames) + "\n")
                self._file_handle.flush()

    async def _flush_buffer(self):
        if not self._buffer:
            return
        await self._ensure_file_open()
        if self._file_handle:
            self._file_handle.write("\n".join(self._buffer) + "\n")
            self._file_handle.flush()
            self._buffer.clear()