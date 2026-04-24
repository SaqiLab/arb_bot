"""mexc_api_client.py - MEXC REST API client (signing, balances, orders)."""

import asyncio
import aiohttp
import hmac
import hashlib
import time
import urllib.parse
import orjson
from decimal import Decimal
from typing import Dict, Any, Optional

class MEXCAPIClient:
    def __init__(self, api_key: str, secret_key: str, base_url: str = "https://api.mexc.com"):
        self.api_key = api_key
        self.secret_key = secret_key
        self.base_url = base_url
        self.session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session

    async def close_session(self):
        if self.session and not self.session.closed:
            await self.session.close()

    def _sign_request(self, params: Dict[str, Any] = None) -> str:
        """
        MEXC API v3 signature format (from working testlistenkey.py)
        - Creates query string from sorted params
        - Signs the query string with HMAC SHA256
        - Returns the full URL with signature appended
        """
        if params is None:
            params = {}
        
        # Add required parameters
        params["timestamp"] = str(int(time.time() * 1000))
        params["recvWindow"] = "5000"
        
        # Create query string from sorted params (excluding signature)
        query_string = urllib.parse.urlencode(sorted(params.items()))
        
        # Sign the query string
        signature = hmac.new(
            self.secret_key.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        
        # Return full query string with signature appended
        return f"{query_string}&signature={signature}"

    async def _make_request(self, method: str, path: str, params: Dict[str, Any] = None, signed: bool = False) -> Dict[str, Any]:
        session = await self._get_session()
        url = f"{self.base_url}{path}"
        
        headers = {"X-MEXC-APIKEY": self.api_key, "Content-Type": "application/json"}
        
        if signed:
            query_string = self._sign_request(params)
            url = f"{url}?{query_string}"
        
        try:
            if method == "GET":
                async with session.get(url, headers=headers) as resp:
                    resp.raise_for_status()
                    return await resp.json(loads=orjson.loads)
            elif method == "POST":
                async with session.post(url, headers=headers) as resp:
                    resp.raise_for_status()
                    return await resp.json(loads=orjson.loads)
            elif method == "PUT":
                async with session.put(url, headers=headers) as resp:
                    resp.raise_for_status()
                    return await resp.json(loads=orjson.loads)
            elif method == "DELETE":
                async with session.delete(url, headers=headers) as resp:
                    resp.raise_for_status()
                    return await resp.json(loads=orjson.loads)
        except Exception as e:
            print(f"API request error: {e}")
            raise
        return {}

    async def get_account_info(self) -> Dict[str, Any]:
        return await self._make_request("GET", "/api/v3/account", signed=True)

    async def get_balance(self, asset: str) -> Decimal:
        info = await self.get_account_info()
        for bal in info.get("balances", []):
            if bal["asset"] == asset:
                return Decimal(bal["free"])
        return Decimal("0")

    async def place_order(self, symbol: str, side: str, order_type: str, quantity: Decimal, price: Optional[Decimal] = None) -> Dict[str, Any]:
        params = {"symbol": symbol, "side": side, "type": order_type, "quantity": str(quantity)}
        if price:
            params["price"] = str(price)
        return await self._make_request("POST", "/api/v3/order", params=params, signed=True)