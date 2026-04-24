"""protobuf_decoder.py - Decode MEXC V3 Protobuf bookTicker messages."""

import orjson
from decimal import Decimal
from typing import Optional, Tuple
import logging

# Try to import generated protobuf classes
try:
    from .generated.PushDataV3ApiWrapper_pb2 import PushDataV3ApiWrapper
    from .generated.PublicBookTickerV3Api_pb2 import PublicBookTickerV3Api
    HAS_PROTOBUF = True
except ImportError:
    HAS_PROTOBUF = False
    logging.warning("Protobuf module not found. Falling back to JSON parsing (may fail on binary frames).")

def decode_book_ticker(payload: bytes) -> Optional[Tuple[str, Decimal, Decimal]]:
    """
    Decode binary frame to (symbol, bid_price, ask_price).
    The payload is a PushDataV3ApiWrapper containing channel, symbol, and the actual message.
    Returns None on failure.
    """
    print(f"[DECODE] Received {len(payload)} bytes")
    if HAS_PROTOBUF:
        try:
            # First parse the wrapper
            wrapper = PushDataV3ApiWrapper()
            wrapper.ParseFromString(payload)
            
            print(f"[DECODE] Wrapper: channel={wrapper.channel}, symbol={getattr(wrapper, 'symbol', 'N/A')}")
            
            # Check if this is a book ticker message
            if wrapper.HasField('publicBookTicker'):
                book_ticker = wrapper.publicBookTicker
                print(f"[DECODE] Protobuf parsed: bid={book_ticker.bidPrice}, ask={book_ticker.askPrice}")
                bid = Decimal(book_ticker.bidPrice)
                ask = Decimal(book_ticker.askPrice)
                symbol = wrapper.symbol
                return (symbol, bid, ask)
            else:
                print(f"[DECODE] Not a book ticker message: {wrapper.WhichOneof('body')}")
                return None
                
        except Exception as e:
            logging.error(f"Protobuf decode error: {e}")
            print(f"[DECODE] Protobuf error: {e}")
            return None
    else:
        # Fallback: try to parse as JSON (for development without protobuf)
        print("[DECODE] No protobuf, trying JSON fallback")
        try:
            msg = orjson.loads(payload)
            # MEXC V3 JSON format (if any) – adjust based on actual response
            # This is a placeholder; real protobuf is strongly recommended.
            if "d" in msg:
                data = msg["d"]
                symbol = data.get("s", "UNKNOWN")  # Use symbol from data
                bid = Decimal(data.get("b", "0"))
                ask = Decimal(data.get("a", "0"))
                return (symbol, bid, ask)
            else:
                return None
        except Exception:
            return None