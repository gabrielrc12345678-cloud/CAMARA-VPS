from __future__ import annotations

import argparse
import time

import cv2
from dotenv import load_dotenv

from .action_dispatcher import ActionDispatcher
from .ai_bridge import LocalAIBridge
from .camera_capture import LocalCameraCapture
from .config import VisionConfig
from .gesture_classifier import GestureClassifier
from .gesture_guard import GestureGuard
from .hand_tracking import HandTracker
from .overlay import render_overlay
from .person_lock import SinglePersonLock


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Control local por gestos con OpenCV + MediaPipe."
    )
    parser.add_argument(
        "--mode",
        choices=("vision", "combined"),
        default="vision",
        help="vision = solo deteccion local, combined = deteccion + IA local.",
    )
    parser.add_argument("--camera-index", type=int, default=0)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    parser.add_argument("--no-mirror", action="store_true")
    return parser


def main() -> None:
    load_dotenv()
    args = build_parser().parse_args()

    config = VisionConfig(
        camera_index=args.camera_index,
        frame_width=args.width,
        frame_height=args.height,
        flip_horizontal=not args.no_mirror,
    )

    bridge = LocalAIBridge(enabled=args.mode == "combined")
    person_lock = SinglePersonLock(config)
    hand_tracker = HandTracker(config)
    classifier = GestureClassifier()
    guard = GestureGuard(config)
    dispatcher = ActionDispatcher(config)

    last_frame_time = time.perf_counter()
    fps = 0.0

    try:
        with LocalCameraCapture(config) as camera:
            while True:
                frame = camera.read()
                if frame is None:
                    continue

                now = time.monotonic()
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                person, _ = person_lock.update(frame_rgb, now)
                hand_roi = person_lock.build_hand_roi(frame.shape, person)

                hands = []
                primary_hand = None
                candidate = None

                if person is not None and hand_roi is not None:
                    hands = hand_tracker.track(
                        frame_rgb=frame_rgb,
                        frame_shape=frame.shape,
                        roi_bbox=hand_roi,
                        person=person,
                    )
                    primary_hand = hand_tracker.select_primary_hand(hands, person)
                    if primary_hand is not None:
                        candidate = classifier.classify(primary_hand)

                events = guard.update(candidate, now)
                commands = dispatcher.update(candidate, events, frame.shape)
                dispatcher_state = dispatcher.get_state()
                for command in commands:
                    bridge.submit(command, dispatcher_state)

                frame_now = time.perf_counter()
                dt = max(1e-6, frame_now - last_frame_time)
                fps = 0.9 * fps + 0.1 * (1.0 / dt) if fps else 1.0 / dt
                last_frame_time = frame_now

                overlay = render_overlay(
                    frame,
                    person=person,
                    hand_roi=hand_roi,
                    hands=hands,
                    primary_hand=primary_hand,
                    candidate_name=candidate.name if candidate else "none",
                    candidate_notes=candidate.notes if candidate else "sin mano valida",
                    dispatcher_state=dispatcher_state,
                    bridge_state=bridge.get_state(),
                    fps=fps,
                )
                cv2.imshow("Gunter Vision Control", overlay)

                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
                if key == ord("r"):
                    guard.reset()
                    dispatcher.reset()
                    bridge.reset_feedback()
    finally:
        hand_tracker.close()
        person_lock.close()
        bridge.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
