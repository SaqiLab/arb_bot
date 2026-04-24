"""websocket_manager2.py - Manages MEXC V3 WebSocket connection (Protobuf)."""


import asyncio
import time
import logging
from typing import Set, Callable, Optional
import websockets
import orjson
from decimal import Decimal

# Try to import from the current package or directly
try:
    from .protobuf_decoder import decode_book_ticker
except (ImportError, ValueError):
    from protobuf_decoder import decode_book_ticker

class MEXCWebSocketManager:
    def __init__(self, symbols: Set[str], on_snapshot: Callable[[str, Decimal, Decimal], None], conn_name: str = "MEXC_V3", listenkey_manager=None):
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
            # Cancel the task to ensure it stops immediately
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _run(self):
        backoff = 1
        max_backoff = 60
        while not self._stop_event.is_set():
            try:
                await self._connect_and_subscribe()
                backoff = 1  # reset on success
            except asyncio.CancelledError:
                break
            except Exception as e:
                logging.error(f"WebSocket error: {e}, reconnecting in {backoff}s")
                await asyncio.sleep(backoff)
                backoff = min(max_backoff, backoff * 2)

    async def _connect_and_subscribe(self):
        # Get listenKey if manager exists
        ws_url = self._ws_url
        if self.listenkey_manager:
            try:
                listen_key = await self.listenkey_manager.get_listen_key()
                if listen_key:
                    ws_url = f"{self._ws_url}?listenKey={listen_key}"
                    print(f"[WS] Using authenticated URL with listenKey")
            except Exception as e:
                print(f"[WS] Error getting listenKey: {e}")
        
        if ws_url == self._ws_url:
            print("[WS] Using unauthenticated URL (may fail for some symbols)")

        async with websockets.connect(ws_url, ping_interval=20, ping_timeout=10) as ws:
            print(" WebSocket connected")
            
            # MEXC Spot V3 Protobuf subscription
            # Method: SUBSCRIPTION (all caps)
            # Channel: spot@public.bookTicker.v3.api.pb@100ms@<SYMBOL>
            # We also try the standard JSON channel as a fallback
            channels = []
            for sym in sorted(list(self.symbols)):
                channels.append(f"spot@public.aggre.bookTicker.v3.api.pb@100ms@{sym.upper()}")
                
                
            subscribe_msg = {
                "method": "SUBSCRIPTION",
                "params": channels
            }
            
            await ws.send(orjson.dumps(subscribe_msg))
            logging.info(f"Subscribed to {len(self.symbols)} symbols")

            # Receive frames
            async for message in ws:
                if self._stop_event.is_set():
                    break
                
                # message can be bytes (binary) or str (text)
                if isinstance(message, bytes):
                    decoded = decode_book_ticker(message)
                    if decoded:
                        symbol, bid, ask = decoded
                        if symbol in self.symbols:
                            self.on_snapshot(symbol, bid, ask)
                
                elif isinstance(message, str):
                    try:
                        data = orjson.loads(message)
                        # Handle JSON market data fallback
                        if "d" in data and "c" in data and "bookTicker" in data["c"]:
                            d = data["d"]
                            symbol = d.get("s")
                            bid = Decimal(d.get("p", "0"))
                            ask = Decimal(d.get("a", "0"))
                            if symbol in self.symbols:
                                self.on_snapshot(symbol, bid, ask)
                        
                        # Handle server responses
                        elif "code" in data:
                            if data["code"] == 0:
                                logging.info(f"Subscription confirmed: {data}")
                            else:
                                logging.warning(f"Subscription error: {data}")
                        
                        # Handle ping/pong
                        elif "ping" in data:
                            pong = {"pong": data["ping"]}
                            await ws.send(orjson.dumps(pong))
                    except Exception:
                        pass
