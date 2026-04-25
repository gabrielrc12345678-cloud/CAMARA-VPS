from __future__ import annotations

from copy import deepcopy
from threading import Lock
from time import time
from typing import Any

_LOCK = Lock()
_VISION_STATUS: dict[str, Any] = {
    "updated_at": None,
    "stream_active": False,
    "fps": 0.0,
    "mode": "unknown",
    "gesture": "none",
    "fingers": "-",
    "task_state": "-",
    "selected_option": "-",
    "zoom_level": 1.0,
    "rotation_deg": 0.0,
    "option_labels": [],
    "option_index": 0,
    "safe_activation_gestures": [],
    "unsafe_activation_gestures": [],
    "ai_busy": False,
    "ai_pending_requests": 0,
    "last_action": "Sin acciones.",
    "last_response": "Sin respuesta.",
    "last_error": "",
    "show_overlay_text": False,
}


def update_vision_status(**values: Any) -> None:
    with _LOCK:
        _VISION_STATUS.update(values)
        _VISION_STATUS["updated_at"] = time()


def get_vision_status() -> dict[str, Any]:
    with _LOCK:
        return deepcopy(_VISION_STATUS)
