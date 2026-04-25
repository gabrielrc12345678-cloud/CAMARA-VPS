from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class BBox:
    x: int
    y: int
    width: int
    height: int

    @property
    def x2(self) -> int:
        return self.x + self.width

    @property
    def y2(self) -> int:
        return self.y + self.height

    @property
    def area(self) -> int:
        return max(0, self.width) * max(0, self.height)

    @property
    def center(self) -> tuple[float, float]:
        return (self.x + self.width / 2.0, self.y + self.height / 2.0)

    def contains(self, point: tuple[float, float], padding: int = 0) -> bool:
        px, py = point
        return (
            self.x - padding <= px <= self.x2 + padding
            and self.y - padding <= py <= self.y2 + padding
        )

    def clamp(self, frame_width: int, frame_height: int) -> "BBox":
        x = max(0, min(self.x, frame_width))
        y = max(0, min(self.y, frame_height))
        x2 = max(0, min(self.x2, frame_width))
        y2 = max(0, min(self.y2, frame_height))
        return BBox(x=x, y=y, width=max(0, x2 - x), height=max(0, y2 - y))

    def expand(
        self,
        left: float,
        top: float,
        right: float | None = None,
        bottom: float | None = None,
    ) -> "BBox":
        right = left if right is None else right
        bottom = top if bottom is None else bottom
        return BBox(
            x=int(self.x - left),
            y=int(self.y - top),
            width=int(self.width + left + right),
            height=int(self.height + top + bottom),
        )

    def iou(self, other: "BBox") -> float:
        left = max(self.x, other.x)
        top = max(self.y, other.y)
        right = min(self.x2, other.x2)
        bottom = min(self.y2, other.y2)
        intersection = max(0, right - left) * max(0, bottom - top)
        union = self.area + other.area - intersection
        if union <= 0:
            return 0.0
        return intersection / union


@dataclass
class LockedPerson:
    bbox: BBox
    confidence: float
    last_seen: float
    stale: bool = False


@dataclass
class TrackedHand:
    label: str
    score: float
    bbox: BBox
    wrist_px: tuple[int, int]
    landmarks_px: list[tuple[int, int]]
    landmarks_norm: list[tuple[float, float, float]]


@dataclass
class GestureCandidate:
    name: str
    confidence: float
    finger_states: dict[str, bool]
    palm_center_norm: tuple[float, float]
    index_tip_norm: tuple[float, float] | None
    palm_size_norm: float
    hand_angle_deg: float
    notes: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class GestureEvent:
    name: str
    kind: str
    timestamp: float
    confidence: float
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ActionCommand:
    name: str
    description: str
    safe: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)
