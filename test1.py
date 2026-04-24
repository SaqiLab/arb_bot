import asyncio
import websockets
import orjson
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s', datefmt='%H:%M:%S')

async def test_channel(channel, use_id=True):
    uri = "wss://wbs-api.mexc.com/ws"
    async with websockets.connect(uri) as ws:
        sub = {"method": "SUBSCRIPTION", "params": [channel]}
        if use_id:
            sub["id"] = 1
        await ws.send(orjson.dumps(sub))
        print(f"📤 Testing: {channel}")
        
        # Wait for initial response (5 sec)
        try:
            msg = await asyncio.wait_for(ws.recv(), timeout=5)
            if isinstance(msg, str):
                data = orjson.loads(msg)
                if "code" in data:
                    if data["code"] == 0:
                        print(f"   ✅ Subscription confirmed")
                        return True
                    else:
                        print(f"   ❌ Error: {data}")
                        return False
                else:
                    print(f"   📄 Received: {data}")
                    return True
        except asyncio.TimeoutError:
            print("   ⏳ No immediate confirmation")
            # Wait a bit longer for data (binary or text)
            try:
                msg = await asyncio.wait_for(ws.recv(), timeout=10)
                if isinstance(msg, bytes):
                    print(f"   🔢 Got binary ({len(msg)} bytes) - STREAM WORKING")
                    return True
                else:
                    print(f"   📄 Got text: {msg[:100]}")
                    return True
            except asyncio.TimeoutError:
                print("   ❌ No data received after 10s")
                return False

async def main():
    channels = [
        # Official doc format
        "spot@public.aggre.bookTicker.v3.api.pb@100ms@BTCUSDT",
        "spot@public.aggre.bookTicker.v3.api.pb@BTCUSDT",
        # Without 'aggre'
        "spot@public.bookTicker.v3.api.pb@100ms@BTCUSDT",
        "spot@public.bookTicker.v3.api.pb@BTCUSDT",
        # Lowercase symbol variants
        "spot@public.aggre.bookTicker.v3.api.pb@100ms@btcusdt",
        "spot@public.bookTicker.v3.api.pb@100ms@btcusdt",
        # JSON versions (if available)
        "spot@public.aggre.bookTicker.v3.api@100ms@BTCUSDT",
        "spot@public.bookTicker.v3.api@100ms@BTCUSDT",
        # Trade stream as sanity check (should definitely work)
        "spot@public.aggre.deals.v3.api.pb@100ms@BTCUSDT",
    ]
    
    for ch in channels:
        success = await test_channel(ch, use_id=True)
        if success:
            print(f"\n🎉 WORKING CHANNEL: {ch}\n")
            return
        # Also test without id
        success = await test_channel(ch, use_id=False)
        if success:
            print(f"\n🎉 WORKING CHANNEL (no id): {ch}\n")
            return
        await asyncio.sleep(1)  # avoid rate limit

    print("\n❌ None of the tested channels worked.")

if __name__ == "__main__":
    asyncio.run(main())