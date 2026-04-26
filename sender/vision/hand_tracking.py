from __future__ import annotations

import math

import mediapipe as mp

from .config import VisionConfig
from .app_types import BBox, LockedPerson, TrackedHand


class HandTracker:
    def __init__(self, config: VisionConfig):
        self._config = config
        self._tracker = mp.solutions.hands.Hands(
            static_image_mode=False,
            max_num_hands=config.max_hands,
            model_complexity=config.hand_model_complexity,
            min_detection_confidence=config.hand_detection_confidence,
            min_tracking_confidence=config.hand_tracking_confidence,
        )

    def close(self) -> None:
        self._tracker.close()

    def track(
        self,
        frame_rgb,
        frame_shape: tuple[int, int, int],
        roi_bbox: BBox,
        person: LockedPerson,
    ) -> list[TrackedHand]:
        frame_height, frame_width = frame_shape[:2]
        inv_fw = 1.0 / max(1, frame_width)
        inv_fh = 1.0 / max(1, frame_height)
        x, y, w, h = roi_bbox.x, roi_bbox.y, roi_bbox.width, roi_bbox.height
        crop = frame_rgb[y : y + h, x : x + w]
        if crop.size == 0:
            return []

        result = self._tracker.process(crop)
        hand_landmarks = getattr(result, "multi_hand_landmarks", None) or []
        handedness = getattr(result, "multi_handedness", None) or []
        tracked_hands: list[TrackedHand] = []

        for landmarks, hand_info in zip(hand_landmarks, handedness):
            label = hand_info.classification[0].label if hand_info.classification else "Unknown"
            score = (
                float(hand_info.classification[0].score)
                if hand_info.classification
                else 0.0
            )

            points_px: list[tuple[int, int]] = []
            points_norm: list[tuple[float, float, float]] = []
            for landmark in landmarks.landmark:
                px = int(x + landmark.x * w)
                py = int(y + landmark.y * h)
                px = max(0, min(px, frame_width - 1))
                py = max(0, min(py, frame_height - 1))
                points_px.append((px, py))
                points_norm.append(
                    (
                        px * inv_fw,
                        py * inv_fh,
                        float(landmark.z),
                    )
                )

            if not points_px:
                continue

            wrist = points_px[0]
            if not roi_bbox.contains(wrist, padding=int(person.bbox.width * 0.35)):
                continue

            xs = [point[0] for point in points_px]
            ys = [point[1] for point in points_px]
            bbox = BBox(
                x=min(xs),
                y=min(ys),
                width=max(xs) - min(xs),
                height=max(ys) - min(ys),
            )
            tracked_hands.append(
                TrackedHand(
                    label=label,
                    score=score,
                    bbox=bbox,
                    wrist_px=wrist,
                    landmarks_px=points_px,
                    landmarks_norm=points_norm,
                )
            )

        tracked_hands.sort(
            key=lambda hand: self._hand_priority(hand, person),
            reverse=True,
        )
        return tracked_hands

    def select_primary_hand(
        self,
        hands: list[TrackedHand],
        person: LockedPerson,
    ) -> TrackedHand | None:
        if not hands:
            return None
        return max(hands, key=lambda hand: self._hand_priority(hand, person))

    def _hand_priority(self, hand: TrackedHand, person: LockedPerson) -> float:
        distance = math.dist(hand.bbox.center, person.bbox.center)
        return hand.bbox.area - distance
