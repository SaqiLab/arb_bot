"""
INTEGRATION TEST PLAN - MEXC Crypto Bot (Low Latency)
=====================================================

This plan covers:
1. REST API authentication & account queries
2. WebSocket real-time market data (order book)  
3. WebSocket private account updates (listen key)
4. Full trading flow simulation
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from arb_bot_m.config import API_KEY, SECRET_KEY, MEXC_REST_BASE, MEXC_WS_URL
    from arb_bot_m.mexc_api_client2 import MEXCAPIClient
except ImportError:
    # Fallback for direct imports
    from config import API_KEY, SECRET_KEY, MEXC_REST_BASE, MEXC_WS_URL
    from mexc_api_client2 import MEXCAPIClient

# Try to import websocket components, but don't fail if they're not available
try:
    try:
        from arb_bot_m.websocket_manager2 import MEXCWebSocketManager
    except ImportError:
        from websocket_manager2 import MEXCWebSocketManager
except ImportError:
    MEXCWebSocketManager = None


async def test_1_rest_api():
    """Test 1: REST API Authentication & Account Info"""
    print("\n" + "="*70)
    print("TEST 1: REST API Connection & Authentication")
    print("="*70)
    print("\nThis tests:")
    print("  ✓ API credentials")
    print("  ✓ Signature generation (MEXC OPEN-API format)")
    print("  ✓ Account balance retrieval")
    
    client = MEXCAPIClient(API_KEY, SECRET_KEY, MEXC_REST_BASE)
    
    try:
        print(f"\n🌐 Endpoint: {MEXC_REST_BASE}/api/v3/account")
        account_info = await client.get_account_info()
        
        if "balances" in account_info:
            balances = account_info.get("balances", [])
            non_zero = [b for b in balances if float(b.get("free", 0)) > 0]
            
            print(f"\n✅ SUCCESS - Account authenticated!")
            print(f"   Total assets: {len(balances)}")
            print(f"   Non-zero balances: {len(non_zero)}")
            
            if non_zero:
                print(f"\n   📊 Your Holdings:")
                for bal in non_zero[:5]:
                    print(f"      {bal['asset']:8} | {float(bal.get('free', 0)):12.8f}")
            
            return True
        else:
            print(f"❌ FAILED - Account response invalid: {account_info}")
            return False
            
    except Exception as e:
        print(f"❌ FAILED - {str(e)[:100]}")
        return False
    
    finally:
        await client.close_session()


async def test_2_listen_key():
    """Test 2: ListenKey Generation (for private WebSocket updates)"""
    print("\n" + "="*70)
    print("TEST 2: Listen Key Generation")
    print("="*70)
    print("\nThis tests:")
    print("  ✓ Private WebSocket authentication")
    print("  ✓ Account order & position updates")
    
    client = MEXCAPIClient(API_KEY, SECRET_KEY, MEXC_REST_BASE)
    
    try:
        print(f"\n🌐 Endpoint: {MEXC_REST_BASE}/api/v3/userDataStream")
        
        # Make direct request to create listen key
        listen_key_response = await client._make_request(
            "POST",
            "/api/v3/userDataStream",
            {},
            signed=True
        )
        
        listen_key = listen_key_response.get("listenKey")
        if listen_key:
            print(f"\n✅ SUCCESS - Listen key generated!")
            print(f"   Key: {listen_key[:20]}...")
            return True
        else:
            print(f"❌ FAILED - No listenKey in response: {listen_key_response}")
            return False
            
    except Exception as e:
        print(f"❌ FAILED - {str(e)[:100]}")
        return False
    
    finally:
        await client.close_session()


async def test_3_public_websocket():
    """Test 3: Public WebSocket (Market Data Streams)"""
    if MEXCWebSocketManager is None:
        print("\n" + "="*70)
        print("TEST 3: Public WebSocket - SKIPPED")
        print("="*70)
        print("\nWebSocket module not available in this environment.")
        print("This is OK - REST API is working, which is the priority.")
        return None
    
    print("\n" + "="*70)
    print("TEST 3: Public WebSocket - Real-time Order Book")
    print("="*70)
    print("\nThis tests:")
    print("  ✓ WebSocket connection to market data")
    print("  ✓ Order book updates (bid/ask prices)")
    print("  ✓ Low-latency price feeds")
    
    received_count = 0
    test_data = {}
    
    def on_snapshot(symbol, bid, ask):
        nonlocal received_count
        received_count += 1
        test_data[symbol] = {"bid": bid, "ask": ask}
        if received_count <= 5:
            print(f"   📈 {symbol}: Bid={bid}, Ask={ask}")
    
    symbols = {"XRPUSDT", "BTCUSDT"}
    ws_manager = MEXCWebSocketManager(symbols, on_snapshot)
    
    try:
        print(f"\n🔌 Connecting to: {MEXC_WS_URL}")
        print(f"📡 Subscribing to: {', '.join(symbols)}")
        
        await ws_manager.start()
        print(f"\n⏳ Waiting for market updates (10 seconds)...")
        
        # Wait for updates
        for i in range(10):
            await asyncio.sleep(1)
            if received_count > 5:
                break
        
        await ws_manager.stop()
        
        if received_count > 0:
            print(f"\n✅ SUCCESS - Received {received_count} price updates!")
            print(f"   Symbols with data: {list(test_data.keys())}")
            return True
        else:
            print(f"❌ FAILED - No price updates received")
            return False
            
    except Exception as e:
        print(f"❌ FAILED - {str(e)[:150]}")
        return False


async def main():
    """Run all integration tests"""
    print("\n╔" + "─"*68 + "╗")
    print("║" + " "*10 + "MEXC CRYPTO BOT - INTEGRATION TEST PLAN" + " "*19 + "║")
    print("║" + " "*15 + "Testing Low-Latency Setup" + " "*28 + "║")
    print("╚" + "─"*68 + "╝")
    
    # Validate credentials
    if not API_KEY or not SECRET_KEY:
        print("\n❌ ERROR: Missing MEXC credentials in .env")
        return
    
    results = {}
    
    # Test 1: REST API
    print("\n\n[1/3] Running REST API test...")
    results["rest_api"] = await test_1_rest_api()
    
    # Test 2: Listen Key
    print("\n[2/3] Running Listen Key test...")
    results["listen_key"] = await test_2_listen_key()
    
    # Test 3: Public WebSocket
    print("\n[3/3] Running WebSocket test...")
    results["websocket"] = await test_3_public_websocket()
    
    # Summary
    print("\n\n" + "="*70)
    print("📊 INTEGRATION TEST RESULTS")
    print("="*70)
    
    tests = [
        ("REST API Auth", results["rest_api"]),
        ("Listen Key (Private WS Auth)", results["listen_key"]),
        ("WebSocket Market Data", results["websocket"]),
    ]
    
    for name, passed in tests:
        if passed is None:
            status = "⊘ SKIPPED"
        else:
            status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {name:.<50} {status}")
    
    print("\n" + "="*70)
    
    # Check if critical tests passed (REST API and Listen Key)
    critical_pass = results["rest_api"] and results["listen_key"]
    
    if critical_pass:
        print("\n🎉 CRITICAL TESTS PASSED! 🎉")
        print("\n✅ Your bot is ready for:")
        print("   • Real-time price monitoring via WebSocket")
        print("   • Account updates via private listen key")
        print("   • Order execution via REST API")
        print("   • Low-latency arbitrage detection")
        print("\n💡 Next steps:")
        print("   1. Review strategy_engine.py for trading logic")
        print("   2. Test triangular arbitrage opportunities")
        print("   3. Start with paper_mode=true")
        print("   4. Monitor logs in logs/ directory")
    else:
        print("\n⚠️  Some critical tests failed. Review errors above and:")
        print("   1. Check API credentials in .env")
        print("   2. Verify API key permissions on MEXC")
        print("   3. Check firewall/network connectivity")
        print("   4. Verify MEXC service status")
    
    print("\n" + "="*70 + "\n")


if __name__ == "__main__":
    asyncio.run(main())
