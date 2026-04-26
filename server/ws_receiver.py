from __future__ import annotations

import asyncio
import json
import threading
from typing import Any

import websockets

from stream_state import StreamState


class WsReceiver:
    def __init__(self, state: StreamState, host: str, port: int):
        self._state = state
        self._host = host
        self._port = port
        self._thread: threading.Thread | None = None
        self._connected = 0
        self._connected_lock = threading.Lock()

    def start_in_background(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, name="ws-receiver", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        asyncio.run(self._serve())

    async def _serve(self) -> None:
        async with websockets.serve(self._handler, self._host, self._port, max_size=8_000_000):
            print(f"[ws_receiver] escuchando en ws://{self._host}:{self._port}")
            await asyncio.Future()

    async def _handler(self, websocket: websockets.WebSocketServerProtocol) -> None:
        with self._connected_lock:
            self._connected += 1
            connected = self._connected
        self._state.update_status(sender_connected=True, connected_senders=connected)
        print(f"[ws_receiver] sender conectado ({connected} activo/s)")
        try:
            async for message in websocket:
                if isinstance(message, bytes):
                    self._state.set_frame(message)
                    continue

                payload = self._safe_parse_json(message)
                if payload is None:
                    continue
                if payload.get("type") != "status":
                    continue

                self._state.update_status(
                    sender_name=str(payload.get("sender_name", "-")),
                    mode=str(payload.get("mode", "-")),
                    gesture=str(payload.get("gesture", "-")),
                    fingers=str(payload.get("fingers", "-")),
                    task_state=str(payload.get("task_state", "-")),
                    selected_option=str(payload.get("selected_option", "-")),
                    option_index=int(payload.get("option_index", 0)),
                    option_labels=list(payload.get("option_labels", [])),
                    zoom_level=float(payload.get("zoom_level", 1.0)),
                    rotation_deg=float(payload.get("rotation_deg", 0.0)),
                    ai_busy=bool(payload.get("ai_busy", False)),
                    ai_pending_requests=int(payload.get("ai_pending_requests", 0)),
                    safe_activation_gestures=list(payload.get("safe_activation_gestures", [])),
                    unsafe_activation_gestures=list(payload.get("unsafe_activation_gestures", [])),
                    last_action=str(payload.get("last_action", "-")),
                    last_response=str(payload.get("last_response", "-")),
                    last_error=str(payload.get("last_error", "")),
                    show_overlay_text=bool(payload.get("show_overlay_text", False)),
                    camera_index=int(payload.get("camera_index", 0)),
                    frame_width=int(payload.get("frame_width", 0)),
                    frame_height=int(payload.get("frame_height", 0)),
                    jpeg_quality=int(payload.get("jpeg_quality", 80)),
                    target_fps=int(payload.get("target_fps", 0)),
                )
        except websockets.ConnectionClosed:
            pass
        finally:
            with self._connected_lock:
                self._connected = max(0, self._connected - 1)
                connected = self._connected
            self._state.update_status(sender_connected=connected > 0, connected_senders=connected)
            print(f"[ws_receiver] sender desconectado ({connected} activo/s)")

    @staticmethod
    def _safe_parse_json(raw: str) -> dict[str, Any] | None:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return None
        return parsed if isinstance(parsed, dict) else None
