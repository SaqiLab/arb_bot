import asyncio
import websockets
import orjson
import logging
from decimal import Decimal

# Import your protobuf decoder
from protobuf_decoder2 import decode_book_ticker

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s', datefmt='%H:%M:%S')

async def test_ws():
    uri = "wss://wbs-api.mexc.com/ws"
    
    async with websockets.connect(uri) as ws:
        print("✅ Connected")
        
        # CORRECT channel from official docs
        channel = "spot@public.aggre.bookTicker.v3.api.pb@100ms@BTCUSDT"
        sub = {
            "method": "SUBSCRIPTION",
            "params": [channel],
            "id": 1
        }
        await ws.send(orjson.dumps(sub))
        print(f"📤 Sent subscription: {sub}")
        
        # Expect confirmation (optional, server may not send for Protobuf streams)
        try:
            response = await asyncio.wait_for(ws.recv(), timeout=5)
            if isinstance(response, str):
                data = orjson.loads(response)
                if "code" in data:
                    if data["code"] == 0:
                        print("✅ Subscription confirmed")
                    else:
                        print(f"❌ Subscription error: {data}")
                        return
        except asyncio.TimeoutError:
            print("⚠️ No confirmation (normal for Protobuf streams)")
        
        print("⏳ Waiting for book ticker updates (binary Protobuf)...")
        count = 0
        while count < 5:
            try:
                msg = await asyncio.wait_for(ws.recv(), timeout=30)
            except asyncio.TimeoutError:
                print("⌛ Timeout")
                break
            
            if isinstance(msg, bytes):
                # Decode Protobuf binary
                decoded = decode_book_ticker(msg)
                if decoded:
                    symbol, bid, ask = decoded
                    count += 1
                    print(f"📊 [{count}] {symbol} Bid: {bid} Ask: {ask}")
                else:
                    print(f"🔢 Binary {len(msg)} bytes (decode failed)")
            else:
                data = orjson.loads(msg)
                if "ping" in data:
                    await ws.send(orjson.dumps({"pong": data["ping"]}))
                    print("🏓 Pong")
                elif "code" in data:
                    print(f"ℹ️ Server: {data}")
                else:
                    print(f"📄 Text: {data}")

asyncio.run(test_ws())