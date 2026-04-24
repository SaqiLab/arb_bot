import json
import time
import threading
import websocket
import config
import generated.PushDataV3ApiWrapper_pb2 as PushDataV3ApiWrapper_pb2
import generated.PublicDealsV3Api_pb2 as PublicDealsV3Api_pb2



class MexcWebSocketClient:
    def __init__(self, api_key=None, api_secret=None):
        self.api_key = api_key
        self.api_secret = api_secret
        self.ws = None
        self.is_running = False
        self.subscribed_channels = set()

    def on_message(self, ws, message):
        """Handle incoming WebSocket messages (binary protobuf)."""
        try:
            # Parse the wrapper
            wrapper = PushDataV3ApiWrapper_pb2.PushDataV3ApiWrapper()
            wrapper.ParseFromString(message)

            channel = wrapper.channel
            print(f"Received message on channel: {channel}")

            # Based on channel, access the appropriate field
            if "public.aggre.deals" in channel:
                # Aggregated trades
                deals = wrapper.public_aggre_deals
                print(f"  Deals count: {len(deals.deals)}")
                for deal in deals.deals[:3]:  # show first 3
                    print(f"    Price: {deal.price}, Qty: {deal.quantity}, Time: {deal.time}")
            elif "public.increase.depths" in channel:
                depth = wrapper.public_increase_depths
                print(f"  Asks: {len(depth.asks)}, Bids: {len(depth.bids)}")
                if depth.asks:
                    print(f"  First ask: {depth.asks[0].price} @ {depth.asks[0].quantity}")
            elif "public.limit.depths" in channel:
                depth = wrapper.public_limit_depths
                print(f"  Limit depth - Asks: {len(depth.asks)}, Bids: {len(depth.bids)}")
            elif "private.orders" in channel:
                orders = wrapper.private_orders
                print(f"  Order update: ID={orders.id}, Status={orders.status}")
            elif "private.account" in channel:
                account = wrapper.private_account
                print(f"  Balance: {account.vcoin_name} - {account.balance_amount}")
            else:
                print("  (No specific handler for this channel type)")

        except Exception as e:
            print(f"Error parsing message: {e}")

    def on_error(self, ws, error):
        print(f"WebSocket error: {error}")

    def on_close(self, ws, close_status_code, close_msg):
        print(f"WebSocket closed: {close_status_code} - {close_msg}")
        self.is_running = False

    def on_open(self, ws):
        print("WebSocket connection opened")
        
        # Subscribe to channels – adjust symbols as needed
        channels = [
            "spot@public.aggre.deals.v3.api.pb@BTCUSDT",
            "spot@public.increase.depths.v3.api.pb@BTCUSDT"
        ]
        for ch in channels:
            self.subscribe(ch)
        
        self.start_heartbeat()

    def subscribe(self, channel):
        if channel in self.subscribed_channels:
            return
        msg = {"method": "SUBSCRIPTION", "params": [channel]}
        self.ws.send(json.dumps(msg))
        self.subscribed_channels.add(channel)
        print(f"Subscribed to: {channel}")

    def unsubscribe(self, channel):
        if channel not in self.subscribed_channels:
            return
        msg = {"method": "UNSUBSCRIPTION", "params": [channel]}
        self.ws.send(json.dumps(msg))
        self.subscribed_channels.remove(channel)
        print(f"Unsubscribed from: {channel}")

    def send_ping(self):
        if self.ws and self.is_running:
            self.ws.send(json.dumps({"method": "PING"}))
            print("PING sent")

    def start_heartbeat(self):
        def heartbeat():
            while self.is_running:
                time.sleep(30)
                self.send_ping()
        threading.Thread(target=heartbeat, daemon=True).start()

    def connect(self):
        websocket_url = "wss://wbs.mexc.com/ws"
        self.ws = websocket.WebSocketApp(
            websocket_url,
            on_open=self.on_open,
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close
        )
        self.is_running = True
        self.ws.run_forever()

    def disconnect(self):
        self.is_running = False
        if self.ws:
            self.ws.close()

if __name__ == "__main__":
    client = MexcWebSocketClient(api_key=config.API_KEY, api_secret=config.API_SECRET)
    try:
        client.connect()
    except KeyboardInterrupt:
        print("Shutting down...")
        client.disconnect()