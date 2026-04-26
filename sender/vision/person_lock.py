from __future__ import annotations

import math

import mediapipe as mp

from .config import VisionConfig
from .app_types import BBox, LockedPerson


class SinglePersonLock:
    def __init__(self, config: VisionConfig):
        self._config = config
        self._detector = mp.solutions.face_detection.FaceDetection(
            model_selection=0,
            min_detection_confidence=config.face_detection_confidence,
        )
        self._active_person: LockedPerson | None = None
        self._frame_counter = 0
        self._last_detections: list[LockedPerson] = []

    def close(self) -> None:
        self._detector.close()

    def update(
        self,
        frame_rgb,
        now: float,
    ) -> tuple[LockedPerson | None, list[LockedPerson]]:
        self._frame_counter += 1
        height, width = frame_rgb.shape[:2]
        should_detect = (
            self._active_person is None
            or self._frame_counter % self._config.face_refresh_interval == 0
        )

        detections = self._last_detections
        if should_detect:
            result = self._detector.process(frame_rgb)
            detections = self._parse_detections(
                getattr(result, "detections", None) or [],
                width,
                height,
                now,
            )
            self._last_detections = detections

        self._active_person = self._select_active_person(
            detections=detections,
            now=now,
            frame_width=width,
            frame_height=height,
        )
        return self._active_person, detections

    def build_hand_roi(
        self,
        frame_shape: tuple[int, int, int],
        person: LockedPerson | None,
    ) -> BBox | None:
        if person is None:
            return None
        frame_height, frame_width = frame_shape[:2]
        face = person.bbox

        # Usamos la cara para fijar una sola persona y luego expandimos un ROI
        # moderado hacia torso superior y brazos. Asi filtramos gestos de terceros
        # sin montar una arquitectura pesada de multiusuario.
        roi = face.expand(
            left=face.width * 1.5,
            top=face.height * 0.8,
            right=face.width * 1.5,
            bottom=face.height * 4.0,
        )
        return roi.clamp(frame_width=frame_width, frame_height=frame_height)

    def _parse_detections(
        self,
        detections,
        frame_width: int,
        frame_height: int,
        now: float,
    ) -> list[LockedPerson]:
        people: list[LockedPerson] = []
        for detection in detections:
            rel_bbox = detection.location_data.relative_bounding_box
            bbox = BBox(
                x=max(0, int(rel_bbox.xmin * frame_width)),
                y=max(0, int(rel_bbox.ymin * frame_height)),
                width=max(0, int(rel_bbox.width * frame_width)),
                height=max(0, int(rel_bbox.height * frame_height)),
            ).clamp(frame_width=frame_width, frame_height=frame_height)
            if bbox.area <= 0:
                continue
            confidence = float(detection.score[0]) if detection.score else 0.0
            people.append(
                LockedPerson(
                    bbox=bbox,
                    confidence=confidence,
                    last_seen=now,
                    stale=False,
                )
            )
        people.sort(key=lambda item: item.bbox.area, reverse=True)
        return people

    def _select_active_person(
        self,
        detections: list[LockedPerson],
        now: float,
        frame_width: int,
        frame_height: int,
    ) -> LockedPerson | None:
        if not detections:
            if (
                self._active_person is not None
                and now - self._active_person.last_seen <= self._config.person_lock_seconds
            ):
                return LockedPerson(
                    bbox=self._active_person.bbox,
                    confidence=self._active_person.confidence,
                    last_seen=self._active_person.last_seen,
                    stale=True,
                )
            return None

        if self._active_person is None:
            return detections[0]

        active = self._active_person
        best_candidate = detections[0]
        best_score = -math.inf
        frame_diagonal = max(1.0, math.hypot(frame_width, frame_height))
        active_center = active.bbox.center

        for detection in detections:
            center_distance = math.dist(active_center, detection.bbox.center) / frame_diagonal
            score = (
                active.bbox.iou(detection.bbox) * 3.0
                + min(1.5, detection.bbox.area / max(1, active.bbox.area))
                - center_distance * 2.0
            )
            if score > best_score:
                best_score = score
                best_candidate = detection

        candidate_distance = math.dist(active_center, best_candidate.bbox.center) / frame_diagonal
        if (
            active.bbox.iou(best_candidate.bbox) >= self._config.person_match_iou
            or candidate_distance <= self._config.person_match_distance
        ):
            return best_candidate

        if now - active.last_seen <= self._config.person_lock_seconds:
            return LockedPerson(
                bbox=active.bbox,
                confidence=active.confidence,
                last_seen=active.last_seen,
                stale=True,
            )

        return best_candidate
