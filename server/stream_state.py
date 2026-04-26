from __future__ import annotations

from copy import deepcopy
from threading import Lock
from time import monotonic, time
from typing import Any


class StreamState:
    def __init__(self) -> None:
        self._lock = Lock()
        self._latest_frame: bytes | None = None
        self._last_frame_mono: float | None = None
        self._frame_counter_window = 0
        self._fps_window_start = monotonic()
        self._status: dict[str, Any] = {
            "updated_at": None,
            "stream_active": False,
            "sender_connected": False,
            "connected_senders": 0,
            "sender_name": "-",
            "receiver_fps": 0.0,
            "last_frame_age_sec": None,
            "mode": "-",
            "gesture": "-",
            "fingers": "-",
            "task_state": "-",
            "selected_option": "-",
            "option_index": 0,
            "option_labels": [],
            "zoom_level": 1.0,
            "rotation_deg": 0.0,
            "ai_busy": False,
            "ai_pending_requests": 0,
            "safe_activation_gestures": [],
            "unsafe_activation_gestures": [],
            "last_action": "-",
            "last_response": "-",
            "last_error": "",
            "show_overlay_text": False,
            "camera_index": 0,
            "frame_width": 0,
            "frame_height": 0,
            "jpeg_quality": 80,
            "target_fps": 0,
        }

    def set_frame(self, frame_bytes: bytes) -> None:
        now_mono = monotonic()
        now_wall = time()
        with self._lock:
            self._latest_frame = frame_bytes
            self._last_frame_mono = now_mono
            self._frame_counter_window += 1
            elapsed = max(1e-6, now_mono - self._fps_window_start)
            if elapsed >= 1.0:
                self._status["receiver_fps"] = round(self._frame_counter_window / elapsed, 2)
                self._frame_counter_window = 0
                self._fps_window_start = now_mono
            self._status["stream_active"] = True
            self._status["updated_at"] = now_wall

    def update_status(self, **values: Any) -> None:
        with self._lock:
            self._status.update(values)
            self._status["updated_at"] = time()

    def get_frame(self) -> bytes | None:
        with self._lock:
            return self._latest_frame

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            snapshot = deepcopy(self._status)
            if self._last_frame_mono is None:
                snapshot["last_frame_age_sec"] = None
                snapshot["stream_active"] = False
            else:
                age = max(0.0, monotonic() - self._last_frame_mono)
                snapshot["last_frame_age_sec"] = round(age, 2)
                snapshot["stream_active"] = age <= 2.5
            return snapshot
