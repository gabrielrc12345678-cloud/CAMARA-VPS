from __future__ import annotations

import asyncio
import json
import os
import socket
import time
from datetime import datetime

import cv2
import websockets
from dotenv import load_dotenv


def log(message: str) -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}", flush=True)


def env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def open_camera(index: int, width: int, height: int, target_fps: int) -> cv2.VideoCapture:
    cap = cv2.VideoCapture(index)
    if not cap.isOpened():
        raise RuntimeError(f"No se pudo abrir la camara index={index}")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    cap.set(cv2.CAP_PROP_FPS, target_fps)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    log(f"Camara abierta: index={index}, {width}x{height}, target_fps={target_fps}")
    return cap


async def run_sender() -> None:
    load_dotenv()

    ws_url = os.getenv("VPS_WS_URL", "ws://127.0.0.1:8765")
    camera_index = env_int("CAMERA_INDEX", 0)
    frame_width = env_int("FRAME_WIDTH", 960)
    frame_height = env_int("FRAME_HEIGHT", 540)
    jpeg_quality = max(40, min(env_int("JPEG_QUALITY", 80), 95))
    target_fps = max(1, env_int("TARGET_FPS", 15))
    reconnect_seconds = max(1, env_int("RECONNECT_SECONDS", 3))
    sender_name = os.getenv("SENDER_NAME", socket.gethostname())
    show_overlay_text = os.getenv("SHOW_OVERLAY_TEXT", "false").strip().lower() in {"1", "true", "yes", "on"}

    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality]
    frame_interval = 1.0 / target_fps

    cap = open_camera(camera_index, frame_width, frame_height, target_fps)

    while True:
        try:
            log(f"Conectando al VPS: {ws_url}")
            async with websockets.connect(ws_url, ping_interval=20, ping_timeout=20) as ws:
                log("Conexion WebSocket establecida. Enviando frames...")
                last_status_ts = 0.0

                while True:
                    frame_start = time.perf_counter()
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        log("Frame invalido de camara. Reintentando...")
                        await asyncio.sleep(0.1)
                        continue

                    encoded_ok, buffer = cv2.imencode(".jpg", frame, encode_params)
                    if not encoded_ok:
                        continue

                    await ws.send(buffer.tobytes())

                    now = time.monotonic()
                    if now - last_status_ts >= 1.0:
                        status_payload = {
                            "type": "status",
                            "sender_name": sender_name,
                            "mode": "remote_camera",
                            "gesture": "-",
                            "fingers": "-",
                            "task_state": "streaming",
                            "selected_option": "stream",
                            "option_index": 0,
                            "option_labels": ["stream"],
                            "zoom_level": 1.0,
                            "rotation_deg": 0.0,
                            "ai_busy": False,
                            "ai_pending_requests": 0,
                            "safe_activation_gestures": [],
                            "unsafe_activation_gestures": [],
                            "last_action": "Sender enviando frames al VPS.",
                            "last_response": "Stream remoto activo.",
                            "last_error": "",
                            "show_overlay_text": show_overlay_text,
                            "camera_index": camera_index,
                            "frame_width": frame_width,
                            "frame_height": frame_height,
                            "jpeg_quality": jpeg_quality,
                            "target_fps": target_fps,
                        }
                        await ws.send(json.dumps(status_payload))
                        last_status_ts = now

                    elapsed = time.perf_counter() - frame_start
                    wait_time = frame_interval - elapsed
                    if wait_time > 0:
                        await asyncio.sleep(wait_time)
        except (websockets.WebSocketException, OSError) as exc:
            log(f"Conexion perdida ({exc}). Reintentando en {reconnect_seconds}s...")
            await asyncio.sleep(reconnect_seconds)
        except Exception as exc:
            log(f"Error no controlado ({exc}). Reintentando en {reconnect_seconds}s...")
            await asyncio.sleep(reconnect_seconds)


if __name__ == "__main__":
    try:
        asyncio.run(run_sender())
    except KeyboardInterrupt:
        log("Sender detenido por usuario.")
