"""config.py - Load environment variables and constants."""

import os
from decimal import Decimal
from dotenv import load_dotenv

load_dotenv()

# MEXC API
API_KEY = os.getenv("MEXC_API_KEY", "mx0vgl2K4mP4IJKJyp")
SECRET_KEY = os.getenv("MEXC_API_SECRET", "46b48cc967ee4b028142608e011d4205")
MEXC_REST_BASE = "https://api.mexc.com"
MEXC_WS_URL = "wss://wbs-api.mexc.com/ws"  # V3 Protobuf URL

# Trading mode
PAPER_MODE = os.getenv("PAPER_MODE", "true").lower() == "true"

# Risk & profit
MAX_POSITION_XRP = Decimal(os.getenv("MAX_POSITION_XRP", "20"))
MIN_PROFIT_THRESHOLD_PCT = Decimal(os.getenv("MIN_PROFIT_THRESHOLD_PCT", "0.08"))
PROFIT_THRESHOLD = Decimal("1") + (MIN_PROFIT_THRESHOLD_PCT / Decimal("100"))

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "info")
LOG_FILE = os.getenv("LOG_FILE", "")

# Stale feed detection
STALE_FEED_THRESHOLD_MS = int(os.getenv("STALE_FEED_THRESHOLD_MS", "2000"))

# Tax reserve
TAX_RESERVE_ADDRESS = os.getenv("TAX_RESERVE_ADDRESS", "SIMULATED_TAX_ACCOUNT")
TAX_RATE = Decimal("0.5")   # 50% of profit

# Initial capital for paper trading (XRP)
INITIAL_XRP_SEED = Decimal(os.getenv("INITIAL_XRP_SEED", "20"))

# Symbols to monitor (triangles)
SYMBOLS_TO_MONITOR = {"XRPBTC", "BTCUSDT", "XRPUSDT", "XRPETH", "ETHUSDT", "ETHBTC"}

# Triangular cycles (start with XRP, end with XRP)
TRIANGLES = [
    ("XRPBTC", "BTCUSDT", "XRPUSDT"),   # XRP -> BTC -> USDT -> XRP
    ("XRPETH", "ETHUSDT", "XRPUSDT"),   # XRP -> ETH -> USDT -> XRP
]

# Trading fees (MEXC spot maker fee = 0.05% = 0.0005)
TRADING_FEE_RATE = Decimal("0.0005")

# Minimum transfer amounts for tax reserve
MIN_TRANSFER_AMOUNTS = {
    "USDT": Decimal("5"),
    "XRP": Decimal("1"),
    "BTC": Decimal("0.0001"),
    "ETH": Decimal("0.001"),
}