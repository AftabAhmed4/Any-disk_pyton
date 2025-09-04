import asyncio
import websockets
import zlib
import numpy as np
import cv2
import streamlit as st
import json

# ------------------ Connect to host ------------------
async def connect_to_host(ip):
    try:
        async with websockets.connect(f"ws://{ip}:8765", max_size=None) as ws:
            st.success(f"✅ Connected to {ip}")
            placeholder = st.empty()

            # client display size
            client_img_w, client_img_h = 800, 600

            while True:
                # Receive frame
                compressed = await ws.recv()
                data = zlib.decompress(compressed)
                arr = np.frombuffer(data, dtype=np.uint8)
                frame = cv2.imdecode(arr, 1)
                frame_resized = cv2.resize(frame, (client_img_w, client_img_h))

                # Display in Streamlit
                placeholder.image(frame_resized, channels="BGR")

                # Mouse click input
                click_x = st.number_input("Click X", min_value=0, max_value=client_img_w, step=1, key="click_x")
                click_y = st.number_input("Click Y", min_value=0, max_value=client_img_h, step=1, key="click_y")
                if st.button("🖱️ Send Click"):
                    await ws.send(json.dumps({
                        "type": "mouse_click",
                        "x": click_x,
                        "y": click_y,
                        "img_w": client_img_w,
                        "img_h": client_img_h
                    }))

                # Keyboard input
                key_input = st.text_input("Type text to send", key="key_input")
                if st.button("Send Keys"):
                    await ws.send(json.dumps({"type": "keypress", "key": key_input}))

    except Exception as e:
        st.error(f"Connection lost: {e}")

# ------------------ Streamlit UI ------------------
def main():
    st.title("🖥️ Mini AnyDesk - Client")
    host_ip = st.text_input("Enter Host IP", "192.168.0.100")
    if st.button("Connect"):
        asyncio.run(connect_to_host(host_ip))

if __name__ == "__main__":
    main()



# streamlit run client_ui.py