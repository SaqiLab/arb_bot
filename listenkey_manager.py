# arb_bot_m/listenkey_manager.py
import asyncio
from typing import Optional
from decimal import Decimal

class MEXCListenKeyManager:
    def __init__(self, api_client):
        self.api_client = api_client
        self.listen_key: Optional[str] = None
        self._keepalive_task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()

    async def start(self):
        """Create the initial listenKey and start the keepalive loop."""
        await self._create_listen_key()
        self._keepalive_task = asyncio.create_task(self._keepalive_loop())

    async def stop(self):
        """Stop the keepalive loop and clean up."""
        self._stop_event.set()
        if self._keepalive_task:
            self._keepalive_task.cancel()
        # Optional: Delete the listenKey via API on shutdown

    async def _create_listen_key(self):
        """Create a new listenKey via REST API."""
        # This is a placeholder. Replace with actual MEXC API call:
        # POST /api/v3/userDataStream
        response = await self.api_client._make_request("POST", "/api/v3/userDataStream", signed=True)
        self.listen_key = response.get("listenKey")
        print(f"[listenKey] Created: {self.listen_key}")

    async def _keepalive_loop(self):
        """Keep the listenKey alive every 30 minutes."""
        while not self._stop_event.is_set():
            await asyncio.sleep(30 * 60)  # 30 minutes
            for attempt in range(3):  # retry 3 times
                try:
                    await self.api_client._make_request(
                        "PUT", "/api/v3/userDataStream",
                        params={"listenKey": self.listen_key},
                        signed=True,
                    )
                    print("[listenKey] Keepalive sent")
                    break
                except Exception as e:
                    print(f"[listenKey] Keepalive attempt {attempt+1} failed: {e}")
                    if attempt == 2:
                        print("[listenKey] Recreating listenKey...")
                        await self._create_listen_key()
                    await asyncio.sleep(2)

    async def get_listen_key(self) -> str:
        """Return current listenKey, creating one if missing."""
        if not self.listen_key:
            await self._create_listen_key()
        return self.listen_key