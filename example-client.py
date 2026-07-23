import requests
import websocket
import threading
import json
import sys
import time

BASE_URL = "https://api.zero.gbch.dev"
WS_URL = "wss://api.zero.gbch.dev/v1/ws"

print_lock = threading.Lock()
current_user_id = None

def print_banner(text):
    print(f"\n{'='*10} {text} {'='*10}")

def safe_print(text):
    with print_lock:
        print(text)

def api_request(method, endpoint, token=None, json_data=None, allow_409=False):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        resp = requests.request(method, f"{BASE_URL}{endpoint}", headers=headers, json=json_data, timeout=5)
        if resp.status_code == 401:
            safe_print("\n[ERROR] 401 Unauthorized.")
            return False
        if resp.status_code == 409 and allow_409:
            return True
        if resp.status_code >= 400:
            safe_print(f"\n[ERROR] {resp.status_code} {resp.text.strip()}")
            return False
        try:
            return resp.json() if resp.text else True
        except ValueError:
            return True
    except Exception as e:
        safe_print(f"\n[ERROR] {e}")
        return False

def on_message(ws, message):
    try:
        data = json.loads(message)
        event = data.get("event")
        if event == "message_create":
            author_id = data["author"]["id"]
            author = data["author"]["username"]
            content = data["content"]
            # Do not print our own messages (we already see what we typed, dw its not schizo)
            if author_id != current_user_id:
                safe_print(f"\n[{author}]: {content}")
                safe_print("You: ", end="")
    except Exception:
        pass

def on_open(ws, ch_id):
    safe_print("Connected! Listening for new messages...")
    ws.send(json.dumps({"event": "subscribe", "channel_id": ch_id}))

def main():
    global current_user_id

    token = sys.argv[1] if len(sys.argv) > 1 else input("Enter your gbch0 token: ").strip()
    if not token:
        sys.exit(1)

    print_banner("Authenticating")
    user = api_request("GET", "/v1/auth/me", token=token)
    if not user:
        sys.exit(1)
    current_user_id = user["id"]
    print(f"Logged in as: {user['username']}")

    print_banner("Channels")
    channels = api_request("GET", "/v1/channels", token=token)
    if not channels:
        print("No channels available.")
        sys.exit(0)
    for i, ch in enumerate(channels):
        print(f"[{i}] #{ch['name']} - {ch['description']}")

    while True:
        try:
            choice = int(input("\nSelect channel: "))
            selected = channels[choice]
            break
        except (ValueError, IndexError):
            print("Invalid.")

    ch_id = selected["id"]
    api_request("POST", f"/v1/channels/{ch_id}/join", token=token, allow_409=True)

    print_banner("History")
    messages = api_request("GET", f"/v1/channels/{ch_id}/messages?limit=20", token=token)
    if messages:
        for msg in reversed(messages):
            print(f"[{msg['author']['username']}]: {msg['content']}")
    else:
        print("(empty)")

    print_banner("Live Chat")
    ws_app = websocket.WebSocketApp(
        f"{WS_URL}?token={token}",
        on_message=on_message,
        on_error=lambda ws, e: safe_print(f"\n[WS ERROR] {e}"),
        on_close=lambda ws, c, m: safe_print(f"\n[Disconnected]"),
        on_open=lambda ws: on_open(ws, ch_id)
    )

    ws_thread = threading.Thread(target=ws_app.run_forever, daemon=True)
    ws_thread.start()
    time.sleep(1)

    safe_print("\nType a message and press Enter. '/quit' to exit.")
    try:
        while True:
            try:
                msg = input("You: ")
            except EOFError:
                break
            if msg.lower() in ['/quit', '/exit']:
                break
            if not msg.strip():
                continue

            success = api_request("POST", f"/v1/channels/{ch_id}/messages", token=token, json_data={"content": msg})
            if not success:
                safe_print("[Send failed]")
    except KeyboardInterrupt:
        pass
    finally:
        ws_app.close()
        sys.exit(0)

if __name__ == "__main__":
    main()
