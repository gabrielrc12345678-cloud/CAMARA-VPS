from __future__ import annotations

from collections import deque

from .config import VisionConfig
from .app_types import GestureCandidate, GestureEvent


class GestureGuard:
    def __init__(self, config: VisionConfig):
        self._config = config
        self._pending_name: str | None = None
        self._pending_since: float = 0.0
        self._last_observed_name: str | None = None
        self._last_emitted: dict[str, float] = {}
        self._armed: dict[str, bool] = {}
        self._motion_history: deque[tuple[float, tuple[float, float], float]] = deque()

    def reset(self) -> None:
        self._pending_name = None
        self._pending_since = 0.0
        self._last_observed_name = None
        self._last_emitted.clear()
        self._armed.clear()
        self._motion_history.clear()

    def update(
        self,
        candidate: GestureCandidate | None,
        now: float,
    ) -> list[GestureEvent]:
        if candidate is None:
            self._rearm_last_observed()
            self._pending_name = None
            self._motion_history.clear()
            return []

        events: list[GestureEvent] = []
        if candidate.name != self._last_observed_name:
            self._rearm_last_observed()
            self._last_observed_name = candidate.name
            self._pending_name = candidate.name
            self._pending_since = now
        elif self._pending_name is None:
            self._pending_name = candidate.name
            self._pending_since = now

        hold_seconds = self._hold_seconds(candidate.name)

        # No disparamos una accion apenas vemos un gesto. Primero pedimos
        # estabilidad temporal y luego un cooldown. Esa histeresis reduce
        # activaciones accidentales por transiciones o movimientos comunes.
        if (
            candidate.name != "unknown"
            and self._armed.get(candidate.name, True)
            and now - self._pending_since >= hold_seconds
            and now - self._last_emitted.get(candidate.name, -999.0)
            >= self._config.cooldown_seconds
        ):
            events.append(
                GestureEvent(
                    name=candidate.name,
                    kind="static",
                    timestamp=now,
                    confidence=candidate.confidence,
                    metadata=dict(candidate.metadata),
                )
            )
            self._last_emitted[candidate.name] = now
            self._armed[candidate.name] = False

        events.extend(self._detect_dynamic_events(candidate, now))
        return events

    def _detect_dynamic_events(
        self,
        candidate: GestureCandidate,
        now: float,
    ) -> list[GestureEvent]:
        events: list[GestureEvent] = []

        if candidate.name != "open_palm":
            self._motion_history.clear()
            return events

        self._motion_history.append(
            (now, candidate.palm_center_norm, candidate.hand_angle_deg)
        )
        while self._motion_history and now - self._motion_history[0][0] > self._config.dynamic_window_seconds:
            self._motion_history.popleft()

        if len(self._motion_history) < 2:
            return events

        first_time, first_center, first_angle = self._motion_history[0]
        _, last_center, last_angle = self._motion_history[-1]
        dx = last_center[0] - first_center[0]
        dy = last_center[1] - first_center[1]
        angle_delta = self._normalize_angle(last_angle - first_angle)

        if (
            abs(dx) >= self._config.swipe_threshold
            and abs(dy) <= self._config.zoom_threshold * 0.75
        ):
            gesture_name = "swipe_right" if dx > 0 else "swipe_left"
            if self._can_emit_dynamic(gesture_name, now):
                self._last_emitted[gesture_name] = now
                events.append(
                    GestureEvent(
                        name=gesture_name,
                        kind="dynamic",
                        timestamp=now,
                        confidence=min(0.95, abs(dx) / max(0.01, self._config.swipe_threshold)),
                    )
                )
                self._motion_history.clear()
                return events

        if (
            abs(dy) >= self._config.zoom_threshold
            and abs(dx) <= self._config.swipe_threshold * 0.75
        ):
            gesture_name = "zoom_in" if dy < 0 else "zoom_out"
            if self._can_emit_dynamic(gesture_name, now):
                self._last_emitted[gesture_name] = now
                events.append(
                    GestureEvent(
                        name=gesture_name,
                        kind="dynamic",
                        timestamp=now,
                        confidence=min(0.95, abs(dy) / max(0.01, self._config.zoom_threshold)),
                    )
                )
                self._motion_history.clear()
                return events

        if abs(angle_delta) >= self._config.rotation_threshold_deg:
            gesture_name = "rotate_cw" if angle_delta > 0 else "rotate_ccw"
            if self._can_emit_dynamic(gesture_name, now):
                self._last_emitted[gesture_name] = now
                events.append(
                    GestureEvent(
                        name=gesture_name,
                        kind="dynamic",
                        timestamp=now,
                        confidence=min(
                            0.95,
                            abs(angle_delta) / max(1.0, self._config.rotation_threshold_deg),
                        ),
                    )
                )
                self._motion_history.clear()
                return events

        return events

    def _can_emit_dynamic(self, gesture_name: str, now: float) -> bool:
        return now - self._last_emitted.get(gesture_name, -999.0) >= self._config.cooldown_seconds

    def _hold_seconds(self, gesture_name: str) -> float:
        if gesture_name in {"fist", "open_palm", "two_fingers", "thumb_up"}:
            return self._config.mode_hold_seconds
        return self._config.gesture_hold_seconds

    def _rearm_last_observed(self) -> None:
        if self._last_observed_name is not None:
            self._armed[self._last_observed_name] = True
        self._last_observed_name = None

    def _normalize_angle(self, value: float) -> float:
        while value > 180.0:
            value -= 360.0
        while value < -180.0:
            value += 360.0
        return value
