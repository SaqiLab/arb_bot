"""websocket_manager.py - Manages MEXC V3 WebSocket connection (Protobuf)."""

import asyncio
import time
import logging
from typing import Set, Callable, Optional
import websockets
import orjson
from decimal import Decimal

from .protobuf_decoder import decode_book_ticker
from .order_book_cache import OrderBookCache

class MEXCWebSocketManager:
    def __init__(self, symbols: Set[str], on_snapshot: Callable[[str, Decimal, Decimal], None], conn_name: str = "MEXC_V3", listenkey_manager=None,):
        self.symbols = symbols
        self.on_snapshot = on_snapshot
        self.conn_name = conn_name
        self.listenkey_manager = listenkey_manager
        self._ws_url = "wss://wbs-api.mexc.com/ws"
        self._stop_event = asyncio.Event()
        self._task: Optional[asyncio.Task] = None

    async def start(self):
        self._stop_event.clear()
        self._task = asyncio.create_task(self._run())

    async def stop(self):
        self._stop_event.set()
        if self._task:
            await self._task

    async def _run(self):
        backoff = 1
        max_backoff = 60
        while not self._stop_event.is_set():
            try:
                await self._connect_and_subscribe()
                backoff = 1  # reset on success
            except Exception as e:
                logging.error(f"WebSocket error: {e}, reconnecting in {backoff}s")
                await asyncio.sleep(backoff)
                backoff = min(max_backoff, backoff * 2)

    async def _connect_and_subscribe(self):
        # Get listenKey if manager exists
        if self.listenkey_manager:
            listen_key = await self.listenkey_manager.get_listen_key() # Get the current key
            ws_url = f"{self._ws_url}?listenKey={listen_key}" # Append the key to the URL
            print(f"[WS] Using authenticated URL with listenKey")
        else:
            ws_url = self._ws_url
            print("[WS] Using unauthenticated URL (may fail for some symbols)")

        async with websockets.connect(ws_url, ping_interval=20, ping_timeout=10) as ws:
            print("[DEBUG] WebSocket connected")
            subscribe_msg = {
                "method": "SUBSCRIPTION",
                "params": [f"spot@public.bookTicker.v3.api.pb@{sym}" for sym in self.symbols]
            }
            await ws.send(orjson.dumps(subscribe_msg))
            logging.info(f"Subscribed to {len(self.symbols)} symbols")

            # Receive frames
            async for message in ws:
                print(f"[DEBUG] Received message type: {type(message)}, length: {len(message) if message else 0}")
                if self._stop_event.is_set():
                    break
                # message can be bytes (binary) or str (text)
                if isinstance(message, bytes):
                    print(f"[DEBUG] First 20 bytes: {message[:20]}")
                    decoded = decode_book_ticker(message)
                    if decoded:
                        symbol, bid, ask = decoded
                        print(f"[DEBUG] Decoded: {symbol} bid={bid} ask={ask}")
                        if symbol in self.symbols:
                            self.on_snapshot(symbol, bid, ask)
                        else:
                            print(f"[DEBUG] Symbol {symbol} not in subscribed symbols {self.symbols}")
                elif isinstance(message, str):
                    # Possibly a subscription confirmation or ping
                    print(f"[DEBUG] Text message: {message[:200]}")
                    try:
                        data = orjson.loads(message)
                        if "ping" in data:
                            pong = {"pong": data["ping"]}
                            await ws.send(orjson.dumps(pong))
                        elif "code" in data and data["code"] == 0:
                            logging.info(f"Subscription confirmed: {data}")
                    except Exception:
                        pass