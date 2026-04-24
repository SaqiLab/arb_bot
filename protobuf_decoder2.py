"""protobuf_decoder2.py - Decode MEXC V3 Protobuf bookTicker messages."""

import sys
import os
from pathlib import Path
from decimal import Decimal
from typing import Optional, Tuple
import logging

# Add the 'generated' directory to sys.path so that the pb2 files can find each other
generated_path = str(Path(__file__).parent / "generated")
if generated_path not in sys.path:
    sys.path.insert(0, generated_path)

# Strictly import Protobuf classes
try:
    #import PushDataV3ApiWrapper_pb2
    from generated.PushDataV3ApiWrapper_pb2 import PushDataV3ApiWrapper
    HAS_PROTOBUF = True
except ImportError as e:
    HAS_PROTOBUF = False
    logging.error(f"CRITICAL: Protobuf module not found: {e}")
    # We do not fall back to JSON as per user instruction

def decode_book_ticker(payload: bytes) -> Optional[Tuple[str, Decimal, Decimal]]:
    """
    Decode binary frame to (symbol, bid_price, ask_price).
    The payload is a PushDataV3ApiWrapper containing channel, symbol, and the actual message.
    Returns None on failure.
    """
    if not HAS_PROTOBUF:
        print("[DECODE] CRITICAL: Protobuf not initialized")
        return None

    try:
        # First parse the wrapper
        wrapper = PushDataV3ApiWrapper()
        wrapper.ParseFromString(payload)
        
        # Check if this is a book ticker message
        # The wrapper uses 'publicBookTicker' as the field name in the proto definition
        if wrapper.HasField('publicBookTicker'):
            book_ticker = wrapper.publicBookTicker
            bid = Decimal(book_ticker.bidPrice)
            ask = Decimal(book_ticker.askPrice)
            symbol = wrapper.symbol
            return (symbol, bid, ask)
        else:
            # Not a book ticker message
            return None
            
    except Exception as e:
        logging.error(f"Protobuf decode error: {e}")
        return None