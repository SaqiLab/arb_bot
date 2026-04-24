"""
QUICK START GUIDE - Testing MEXC Bot Setup
===========================================

Follow these steps to test your crypto bot's connection to MEXC.
"""

# ============================================================
# STEP 1: Test REST API Authentication (5 seconds)
# ============================================================
#
# Run this first to verify your API credentials are correct:
#
#   $ cd arb_bot_m
#   $ python test_rest_simple.py
#
# Expected output:
#   ✅ Public Ticker:        PASS
#   ✅ Signed Account Info:  PASS
#
# What it tests:
#   • Public endpoints (no auth needed) - confirms MEXC is online
#   • Signed requests (auth needed) - confirms API key & signature work
#   • Account balance retrieval - confirms permissions
#
# If this fails with 400 Bad Request:
#   1. Check .env file has MEXC_API_KEY and MEXC_API_SECRET
#   2. Verify API key was created on https://www.mexc.com/user/openapi
#   3. Ensure API key has "Spot Read" + "Spot Trade" permissions enabled
#   4. Check that your IP is whitelisted (or whitelist disabled)
#

# ============================================================
# STEP 2: Test Full Integration (30 seconds)
# ============================================================
#
# Run this to test REST + WebSocket together:
#
#   $ python test_integration.py
#
# Expected output:
#   TEST 1: REST API Connection - ✅ PASS
#   TEST 2: Listen Key Generation - ✅ PASS  
#   TEST 3: WebSocket Market Data - ✅ PASS
#
# What it tests:
#   ✓ REST API for account info (low frequency, high reliability)
#   ✓ Private listen key for WebSocket (for order updates)
#   ✓ WebSocket for real-time order book (low latency, high frequency)
#
# If WebSocket test fails:
#   1. Check MEXC_WS_URL in config.py: wss://wbs-api.mexc.com/ws
#   2. Verify firewall allows WebSocket (port 443)
#   3. Check if MEXC service is online: https://www.mexcstatus.com
#

# ============================================================
# ARCHITECTURE OVERVIEW
# ============================================================
#
# Your bot uses this architecture for LOW LATENCY:
#
#   ┌─────────────────────────────────────────────────┐
#   │  STRATEGY ENGINE                                │
#   │  (Detects triangular arbitrage opportunities)  │
#   └────────────┬────────────────────────────────────┘
#                │
#         ┌──────┴──────┬──────────────┐
#         │             │              │
#    [RESTful]       [WebSocket]   [WebSocket]
#         │          Market Data    Account Updates
#         │          (Real-time)    (Listen Key)
#         v          (Low latency)
#   ┌─────────────┐
#   │ Account     │    Every 500ms                Every second
#   │ • Balances  │    ┌──────────────┐          ┌──────────────┐
#   │ • Orders    │    │ Order Book   │          │ Listen Key   │
#   │ Execute     │    │ Updates      │          │ Refresh      │
#   └─────────────┘    └──────────────┘          └──────────────┘
#         ⬆               ⬆
#      (Slow)         (Fast - WebSocket)
#      (Reliable)     (Low latency)
#
# Key insight: WebSocket gets market data in real-time,
# REST API handles sensitive operations (order placement, account).
#

# ============================================================
# FILE STRUCTURE
# ============================================================
#
# arb_bot_m/
#   ├── config.py                 ← Your credentials & settings
#   ├── mexc_api_client.py         ← REST API wrapper (just fixed!)
#   ├── websocket_manager.py       ← WebSocket market data
#   ├── listenkey_manager.py       ← Private listen key management
#   ├── strategy_engine.py         ← Arbitrage detection logic
#   ├── trade_executor.py          ← Order placement & execution
#   ├── test_rest_simple.py        ← Simple REST API test
#   ├── test_integration.py        ← Full system test
#   └── logs/                      ← Trade logs & activity logs
#

# ============================================================
# NEXT STEPS AFTER TESTS PASS
# ============================================================
#
# 1. SMOKE TEST (Paper Mode)
#    $ python -c "from arb_bot_m.main import main; import asyncio; asyncio.run(main())"
#    • Watch for triangular arbitrage opportunities
#    • Verify logs are being written
#    • Check strategy_engine.py output
#    • Monitor WebSocket updates in real-time
#
# 2. VERIFY TRADING LOGIC
#    • Edit config.py: MIN_PROFIT_THRESHOLD_PCT = 0.08
#    • Check strategy_engine.py triangle detection
#    • Review fee calculations (0.05% MEXC maker fee)
#
# 3. ENABLE LIVE TRADING
#    • Edit .env: PAPER_MODE=false
#    • Start with MAX_POSITION_XRP=1 (small position)
#    • Have profit_transfer_manager.py review before enabling
#
# 4. MONITOR OPERATIONS
#    $ tail -f logs/arb_bot.log
#    $ tail -f trade_logs/trade_log_*.csv
#

# ============================================================
# TROUBLESHOOTING
# ============================================================
#
# REST API returns 400 Bad Request:
#   → Check API key format (should start with "mx")
#   → Verify .env file has correct KEY and SECRET
#   → Verify no extra spaces in credentials
#
# WebSocket connection times out:
#   → Check firewall allows wss:// (port 443)
#   → Verify MEXC API server is online
#   → Check network connectivity: ping api.mexc.com
#
# WebSocket authentication fails:
#   → Verify ListenKeyManager is working (Test 2)
#   → Check API key has private trade permissions
#   → Verify listen key is being refreshed (expires every 60 min)
#
# No price updates from WebSocket:
#   → Check symbols in config.py (should be exact, e.g., "XRPUSDT")
#   → Verify symbols exist on MEXC and are tradeable
#   → Check subscription message format in websocket_manager.py
#

# ============================================================
# NEXT EXECUTION
# ============================================================
#
# When ready, run:
#
#   python test_rest_simple.py
#
# Then:
#
#   python test_integration.py
#
# Then check logs and deploy!
#

print(__doc__)
