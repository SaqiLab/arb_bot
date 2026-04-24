import time
import hmac
import hashlib
import requests
import urllib.parse
from config import API_KEY, SECRET_KEY, MEXC_REST_BASE


API_KEY = "mx0vgl2K4mP4IJKJyp"
SECRET_KEY = "46b48cc967ee4b028142608e011d4205"
BASE_URL = "https://api.mexc.com"

def sign_request(params: dict = None, body: dict = None) -> str:
    """
    Generates an HMAC SHA256 signature for MEXC API v3.
    The signature is based on the query string concatenated with the request body.
    """
    if params is None:
        params = {}
    if body is None:
        body = {}

    # Combine all parameters for signing
    all_params = {**params, **body}
    
    # Sort parameters alphabetically and form the query string
    param_string = urllib.parse.urlencode(sorted(all_params.items()))
    
    # Generate HMAC SHA256 signature using the secret key
    signature = hmac.new(
        SECRET_KEY.encode('utf-8'),
        param_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    return signature

def mexc_request(method: str, endpoint: str, params: dict = None, signed: bool = False):
    if params is None: params = {}
    headers = {"X-MEXC-APIKEY": API_KEY, "Content-Type": "application/json"}
    
    if signed:
        params["timestamp"] = str(int(time.time() * 1000))
        params["recvWindow"] = "5000"
        # 1. Create the query string from sorted params (excluding signature)
        query_string = urllib.parse.urlencode(sorted(params.items()))
        # 2. Sign that exact string
        signature = hmac.new(SECRET_KEY.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()
        # 3. Append the signature to the end of the query string
        url = f"{BASE_URL}{endpoint}?{query_string}&signature={signature}"
    else:
        url = f"{BASE_URL}{endpoint}"
        if params: url += "?" + urllib.parse.urlencode(params)

    return requests.request(method, url, headers=headers)


if __name__ == "__main__":
    if API_KEY == "YOUR_API_KEY" or SECRET_KEY == "YOUR_SECRET_KEY":
        print("Error: Please replace YOUR_API_KEY and YOUR_SECRET_KEY with your actual credentials.")
    else:
        # Test 1: Account Information (GET /api/v3/account)
        print("--- Testing Account Information ---")
        resp = mexc_request("GET", "/api/v3/account", signed=True)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            print("✅ Account API call successful!")
            # print(resp.json()) # Uncomment to see full account details
        else:
            print(f"❌ Error: {resp.text}")

        # Test 2: Create Listen Key (POST /api/v3/userDataStream)
        print("\n--- Creating Listen Key ---")
        resp = mexc_request("POST", "/api/v3/userDataStream", signed=True)
        print(f"Status: {resp.status_code}")
        if resp.status_code == 200:
            listen_key = resp.json().get('listenKey')
            print(f"✅ Listen Key created: {listen_key}")
            
            # Test 3: Extend Listen Key (PUT /api/v3/userDataStream)
            print(f"\n--- Extending Listen Key: {listen_key} ---")
            resp_extend = mexc_request("PUT", "/api/v3/userDataStream", params={"listenKey": listen_key}, signed=True)
            if resp_extend.status_code == 200:
                print("✅ Listen Key extended successfully!")
            else:
                print(f"❌ Error extending Listen Key: {resp_extend.text}")

            # Test 4: Close Listen Key (DELETE /api/v3/userDataStream)
            print(f"\n--- Closing Listen Key: {listen_key} ---")
            resp_close = mexc_request("DELETE", "/api/v3/userDataStream", params={"listenKey": listen_key}, signed=True)
            if resp_close.status_code == 200:
                print("✅ Listen Key closed successfully!")
            else:
                print(f"❌ Error closing Listen Key: {resp_close.text}")
        else:
            print(f"❌ Error creating Listen Key: {resp.text}")

