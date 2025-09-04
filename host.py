import asyncio
import websockets
import pyautogui
import cv2
import zlib
import numpy as np
import socket
import json

# ------------------ Configuration ------------------
HOST = "0.0.0.0"  # Listen on all interfaces
PORT = 8765
clients = set()
JPEG_QUALITY = 40  # Compress screen to reduce bandwidth
SCREEN_SCALE = 0.5  # Scale down screen before sending

# ------------------ WebSocket handler ------------------
async def handler(ws, path):
    print("✅ New client connected")
    clients.add(ws)

    screen_w, screen_h = pyautogui.size()
    scaled_w, scaled_h = int(screen_w * SCREEN_SCALE), int(screen_h * SCREEN_SCALE)

    try:
        while True:
            # Capture screen
            screenshot = pyautogui.screenshot()
            frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)

            # Resize for performance
            frame_small = cv2.resize(frame, (scaled_w, scaled_h))

            # Compress frame
            _, buffer = cv2.imencode(".jpg", frame_small, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
            compressed = zlib.compress(buffer.tobytes(), level=6)

            # Broadcast to all clients
            dead_clients = []
            for client in clients:
                try:
                    await client.send(compressed)
                except:
                    dead_clients.append(client)
            for dc in dead_clients:
                clients.remove(dc)

            # Receive events from this client
            try:
                msg = await asyncio.wait_for(ws.recv(), timeout=0.01)
                event = json.loads(msg)

                # Map client coords to host screen
                if "img_w" in event and "img_h" in event:
                    scale_x = screen_w / event["img_w"]
                    scale_y = screen_h / event["img_h"]

                if event["type"] == "mouse_click":
                    x = int(event["x"] * scale_x)
                    y = int(event["y"] * scale_y)
                    pyautogui.click(x, y)
                elif event["type"] == "mouse_move":
                    x = int(event["x"] * scale_x)
                    y = int(event["y"] * scale_y)
                    pyautogui.moveTo(x, y)
                elif event["type"] == "keypress":
                    pyautogui.typewrite(event["key"])
            except asyncio.TimeoutError:
                pass

    except Exception as e:
        print("❌ Host error:", e)
    finally:
        clients.remove(ws)

# ------------------ Main server ------------------
async def main():
    # Get host IP (LAN)
    ip = socket.gethostbyname(socket.gethostname())
    print(f"Host running at ws://{ip}:{PORT} (LAN)")
    print(f"Listening on all interfaces: ws://0.0.0.0:{PORT} (WAN if port forwarded / VPN)")

    async with websockets.serve(handler, HOST, PORT, max_size=None):
        await asyncio.Future()  # run forever

if __name__ == "__main__":
    asyncio.run(main())

    
#  python host.py