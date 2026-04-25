from __future__ import annotations

import math

import numpy as np

from .app_types import GestureCandidate, TrackedHand

_FINGER_TIP_INDEX = {
    "thumb": 4,
    "index": 8,
    "middle": 12,
    "ring": 16,
    "pinky": 20,
}


class GestureClassifier:
    def classify(self, hand: TrackedHand) -> GestureCandidate:
        points = np.array(hand.landmarks_norm, dtype=float)
        finger_states = {
            "thumb": self._thumb_extended(points),
            "index": self._finger_extended(points, 5, 6, 7, 8),
            "middle": self._finger_extended(points, 9, 10, 11, 12),
            "ring": self._finger_extended(points, 13, 14, 15, 16),
            "pinky": self._finger_extended(points, 17, 18, 19, 20),
        }

        palm_center = self._palm_center(points)
        index_tip_norm = tuple(points[8][:2])
        palm_size = max(
            1e-6,
            float(np.linalg.norm(points[0][:2] - points[9][:2])),
        )
        hand_angle_deg = math.degrees(
            math.atan2(
                points[17][1] - points[5][1],
                points[17][0] - points[5][0],
            )
        )
        pinch_ratio = float(np.linalg.norm(points[4][:2] - points[8][:2]) / palm_size)
        tip_to_wrist = {
            finger: float(np.linalg.norm(points[tip][:2] - points[0][:2]) / palm_size)
            for finger, tip in _FINGER_TIP_INDEX.items()
        }

        name = "unknown"
        confidence = 0.35

        if (
            finger_states["index"]
            and pinch_ratio < 0.42
            and tip_to_wrist["index"] > 1.1
        ):
            name = "pinch"
            confidence = max(0.75, 1.0 - pinch_ratio)
        elif all(finger_states.values()):
            name = "open_palm"
            confidence = 0.92
        elif (
            not finger_states["index"]
            and not finger_states["middle"]
            and not finger_states["ring"]
            and not finger_states["pinky"]
            and max(
                tip_to_wrist["index"],
                tip_to_wrist["middle"],
                tip_to_wrist["ring"],
                tip_to_wrist["pinky"],
            )
            < 1.75
        ):
            name = "fist"
            confidence = 0.85
        elif (
            finger_states["index"]
            and not finger_states["middle"]
            and not finger_states["ring"]
            and not finger_states["pinky"]
        ):
            name = "pointing"
            confidence = 0.86
        elif (
            finger_states["index"]
            and finger_states["middle"]
            and not finger_states["ring"]
            and not finger_states["pinky"]
        ):
            name = "two_fingers"
            confidence = 0.88
        elif (
            finger_states["thumb"]
            and not finger_states["index"]
            and not finger_states["middle"]
            and not finger_states["ring"]
            and not finger_states["pinky"]
        ):
            name = "thumb_up"
            confidence = 0.82
        elif (
            finger_states["middle"]
            and not finger_states["thumb"]
            and not finger_states["index"]
            and not finger_states["ring"]
            and not finger_states["pinky"]
        ):
            name = "middle_up"
            confidence = 0.8
        elif (
            finger_states["ring"]
            and not finger_states["thumb"]
            and not finger_states["index"]
            and not finger_states["middle"]
            and not finger_states["pinky"]
        ):
            name = "ring_up"
            confidence = 0.8
        elif (
            finger_states["pinky"]
            and not finger_states["thumb"]
            and not finger_states["index"]
            and not finger_states["middle"]
            and not finger_states["ring"]
        ):
            name = "pinky_up"
            confidence = 0.8

        notes = ", ".join(
            finger_name
            for finger_name, is_active in finger_states.items()
            if is_active
        ) or "sin dedos extendidos"

        return GestureCandidate(
            name=name,
            confidence=confidence,
            finger_states=finger_states,
            palm_center_norm=palm_center,
            index_tip_norm=index_tip_norm,
            palm_size_norm=palm_size,
            hand_angle_deg=hand_angle_deg,
            notes=notes,
            metadata={
                "pinch_ratio": pinch_ratio,
                "tip_to_wrist": tip_to_wrist,
                "hand_label": hand.label,
            },
        )

    def _finger_extended(
        self,
        points: np.ndarray,
        mcp_idx: int,
        pip_idx: int,
        dip_idx: int,
        tip_idx: int,
    ) -> bool:
        bend_angle = self._angle(
            points[mcp_idx][:2],
            points[pip_idx][:2],
            points[tip_idx][:2],
        )
        tip_distance = np.linalg.norm(points[tip_idx][:2] - points[0][:2])
        pip_distance = np.linalg.norm(points[pip_idx][:2] - points[0][:2])
        dip_distance = np.linalg.norm(points[dip_idx][:2] - points[0][:2])
        return bend_angle > 155.0 and tip_distance > pip_distance > dip_distance * 0.85

    def _thumb_extended(self, points: np.ndarray) -> bool:
        bend_angle = self._angle(points[1][:2], points[2][:2], points[4][:2])
        spread = np.linalg.norm(points[4][:2] - points[5][:2])
        compact = np.linalg.norm(points[3][:2] - points[5][:2])
        return bend_angle > 145.0 and spread > compact * 1.08

    def _palm_center(self, points: np.ndarray) -> tuple[float, float]:
        palm_points = points[[0, 5, 9, 13, 17], :2]
        center = palm_points.mean(axis=0)
        return float(center[0]), float(center[1])

    def _angle(self, point_a, point_b, point_c) -> float:
        vector_ab = np.array(point_a) - np.array(point_b)
        vector_cb = np.array(point_c) - np.array(point_b)
        norm_product = np.linalg.norm(vector_ab) * np.linalg.norm(vector_cb)
        if norm_product == 0:
            return 0.0
        cosine = np.clip(np.dot(vector_ab, vector_cb) / norm_product, -1.0, 1.0)
        return float(np.degrees(np.arccos(cosine)))
