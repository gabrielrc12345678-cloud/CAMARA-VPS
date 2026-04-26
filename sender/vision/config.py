from __future__ import annotations

from dataclasses import dataclass, field


DEFAULT_OPTION_LABELS = (
    "estado",
    "reanudar",
    "pausar",
    "siguiente",
    "volver",
)

DEFAULT_FINGER_NOTES = {
    "thumb_up": "confirmar o reanudar",
    "pointing": "seleccionar objetivo",
    "middle_up": "pausar tarea",
    "ring_up": "siguiente paso",
    "pinky_up": "volver atras",
}


@dataclass
class VisionConfig:
    camera_index: int = 0
    frame_width: int = 960
    frame_height: int = 540
    target_fps: int = 30
    flip_horizontal: bool = True
    max_hands: int = 2
    hand_model_complexity: int = 1
    hand_detection_confidence: float = 0.65
    hand_tracking_confidence: float = 0.55
    face_detection_confidence: float = 0.55
    face_refresh_interval: int = 3
    person_lock_seconds: float = 1.2
    person_match_iou: float = 0.12
    person_match_distance: float = 0.18
    gesture_hold_seconds: float = 0.28
    mode_hold_seconds: float = 0.85
    cooldown_seconds: float = 0.85
    dynamic_window_seconds: float = 0.45
    swipe_threshold: float = 0.16
    zoom_threshold: float = 0.14
    rotation_threshold_deg: float = 28.0
    motion_dead_zone: float = 0.05
    pointing_smoothing: float = 0.35
    option_labels: tuple[str, ...] = DEFAULT_OPTION_LABELS
    finger_notes: dict[str, str] = field(
        default_factory=lambda: dict(DEFAULT_FINGER_NOTES)
    )
