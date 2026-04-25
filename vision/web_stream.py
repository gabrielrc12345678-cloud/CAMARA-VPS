from __future__ import annotations

import os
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
from .state import update_vision_status


def _int_from_env(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    try:
        return int(raw_value)
    except ValueError:
        return default


def _bool_from_env(name: str, default: bool) -> bool:
    raw_value = os.getenv(name)
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


def generate_frames():
    load_dotenv()

    config = VisionConfig(
        camera_index=_int_from_env("CAMERA_INDEX", 0),
        frame_width=_int_from_env("FRAME_WIDTH", 960),
        frame_height=_int_from_env("FRAME_HEIGHT", 540),
        target_fps=_int_from_env("TARGET_FPS", 30),
        flip_horizontal=os.getenv("FLIP_HORIZONTAL", "true").lower() != "false",
    )
    jpeg_quality = max(50, min(_int_from_env("JPEG_QUALITY", 80), 95))
    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), jpeg_quality]
    show_overlay_text = _bool_from_env("SHOW_OVERLAY_TEXT", False)

    bridge = LocalAIBridge(enabled=False)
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
                bridge_state = bridge.get_state()

                for command in commands:
                    bridge.submit(command, dispatcher_state)
                bridge_state = bridge.get_state()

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
                    bridge_state=bridge_state,
                    fps=fps,
                    show_text=show_overlay_text,
                )

                update_vision_status(
                    stream_active=True,
                    fps=round(fps, 2),
                    mode=dispatcher_state["mode"],
                    gesture=candidate.name if candidate else "none",
                    fingers=candidate.notes if candidate else "sin mano valida",
                    task_state=dispatcher_state["task_state"],
                    selected_option=dispatcher_state["selected_option"],
                    zoom_level=dispatcher_state["zoom_level"],
                    rotation_deg=dispatcher_state["rotation_deg"],
                    ai_busy=bridge_state["busy"],
                    ai_pending_requests=bridge_state["pending_requests"],
                    last_action=dispatcher_state["last_action"],
                    last_response=bridge_state["last_response"],
                    last_error=bridge_state["last_error"],
                    option_labels=list(dispatcher_state["option_labels"]),
                    option_index=dispatcher_state["option_index"],
                    safe_activation_gestures=list(dispatcher_state["safe_activation_gestures"]),
                    unsafe_activation_gestures=list(dispatcher_state["unsafe_activation_gestures"]),
                    show_overlay_text=show_overlay_text,
                )

                ret, buffer = cv2.imencode(".jpg", overlay, encode_params)
                if not ret:
                    continue

                frame_bytes = buffer.tobytes()

                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
                )

    finally:
        update_vision_status(stream_active=False, show_overlay_text=show_overlay_text)
        hand_tracker.close()
        person_lock.close()
        bridge.close()
        cv2.destroyAllWindows()