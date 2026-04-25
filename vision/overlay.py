from __future__ import annotations

import textwrap

import cv2
import mediapipe as mp

from .app_types import BBox, LockedPerson, TrackedHand


HAND_CONNECTIONS = tuple(mp.solutions.hands.HAND_CONNECTIONS)


def render_overlay(
    frame,
    *,
    person: LockedPerson | None,
    hand_roi: BBox | None,
    hands: list[TrackedHand],
    primary_hand: TrackedHand | None,
    candidate_name: str,
    candidate_notes: str,
    dispatcher_state: dict,
    bridge_state: dict,
    fps: float,
    show_text: bool = False,
):
    _draw_person(frame, person, hand_roi, show_text=show_text)
    _draw_hands(frame, hands, primary_hand, show_text=show_text)
    _draw_cursor(frame, dispatcher_state)
    if show_text:
        _draw_side_panel(
            frame,
            candidate_name=candidate_name,
            candidate_notes=candidate_notes,
            dispatcher_state=dispatcher_state,
            bridge_state=bridge_state,
            fps=fps,
        )
    return frame


def _draw_person(
    frame,
    person: LockedPerson | None,
    hand_roi: BBox | None,
    *,
    show_text: bool,
) -> None:
    if person is None:
        if show_text:
            cv2.putText(
                frame,
                "Esperando rostro principal...",
                (18, 28),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 220, 255),
                2,
                cv2.LINE_AA,
            )
        return

    color = (0, 200, 255) if person.stale else (0, 220, 120)
    bbox = person.bbox
    cv2.rectangle(frame, (bbox.x, bbox.y), (bbox.x2, bbox.y2), color, 2)
    if show_text:
        cv2.putText(
            frame,
            "Usuario bloqueado" + (" (stale)" if person.stale else ""),
            (bbox.x, max(20, bbox.y - 10)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2,
            cv2.LINE_AA,
        )

    if hand_roi is not None:
        cv2.rectangle(
            frame,
            (hand_roi.x, hand_roi.y),
            (hand_roi.x2, hand_roi.y2),
            (90, 90, 255),
            1,
        )


def _draw_hands(
    frame,
    hands: list[TrackedHand],
    primary_hand: TrackedHand | None,
    *,
    show_text: bool,
) -> None:
    for hand in hands:
        color = (255, 120, 0) if hand is primary_hand else (180, 180, 180)

        for start_idx, end_idx in HAND_CONNECTIONS:
            start_point = hand.landmarks_px[start_idx]
            end_point = hand.landmarks_px[end_idx]
            cv2.line(frame, start_point, end_point, color, 2, cv2.LINE_AA)

        for point in hand.landmarks_px:
            cv2.circle(frame, point, 3, color, -1, cv2.LINE_AA)

        bbox = hand.bbox
        cv2.rectangle(frame, (bbox.x, bbox.y), (bbox.x2, bbox.y2), color, 1)
        if show_text:
            cv2.putText(
                frame,
                f"{hand.label} {hand.score:.2f}",
                (bbox.x, max(18, bbox.y - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                color,
                1,
                cv2.LINE_AA,
            )


def _draw_cursor(frame, dispatcher_state: dict) -> None:
    if dispatcher_state["mode"] != "navigation":
        return

    height, width = frame.shape[:2]
    cursor_x = int(dispatcher_state["cursor"][0] * width)
    cursor_y = int(dispatcher_state["cursor"][1] * height)
    cv2.circle(frame, (cursor_x, cursor_y), 10, (255, 255, 0), 2, cv2.LINE_AA)
    cv2.line(frame, (cursor_x - 16, cursor_y), (cursor_x + 16, cursor_y), (255, 255, 0), 1)
    cv2.line(frame, (cursor_x, cursor_y - 16), (cursor_x, cursor_y + 16), (255, 255, 0), 1)


def _draw_side_panel(
    frame,
    *,
    candidate_name: str,
    candidate_notes: str,
    dispatcher_state: dict,
    bridge_state: dict,
    fps: float,
) -> None:
    panel_width = 360
    height, width = frame.shape[:2]
    x0 = max(0, width - panel_width)
    overlay = frame.copy()
    cv2.rectangle(overlay, (x0, 0), (width, height), (12, 16, 22), -1)
    cv2.addWeighted(overlay, 0.58, frame, 0.42, 0, frame)

    y = 26
    y = _put_panel_line(frame, x0 + 16, y, f"FPS: {fps:.1f}")
    y = _put_panel_line(frame, x0 + 16, y, f"Modo: {dispatcher_state['mode']}")
    y = _put_panel_line(frame, x0 + 16, y, f"Gesto: {candidate_name}")
    y = _put_panel_line(frame, x0 + 16, y, f"Dedos: {candidate_notes}")
    y = _put_panel_line(frame, x0 + 16, y, f"Tarea: {dispatcher_state['task_state']}")
    y = _put_panel_line(frame, x0 + 16, y, f"Opcion: {dispatcher_state['selected_option']}")
    y = _put_panel_line(frame, x0 + 16, y, f"Zoom: {dispatcher_state['zoom_level']:.1f}x")
    y = _put_panel_line(frame, x0 + 16, y, f"Rotacion: {dispatcher_state['rotation_deg']:.0f}°")
    y = _put_panel_line(frame, x0 + 16, y, f"IA: {'ocupada' if bridge_state['busy'] else 'lista'}")
    y = _put_panel_line(frame, x0 + 16, y, f"Cola IA: {bridge_state['pending_requests']}")
    y = _put_panel_line(frame, x0 + 16, y, "Seguros: " + ", ".join(dispatcher_state["safe_activation_gestures"]))
    y = _put_panel_line(frame, x0 + 16, y, "No seguros: " + ", ".join(dispatcher_state["unsafe_activation_gestures"]))

    y += 8
    y = _put_panel_multiline(frame, x0 + 16, y, "Ultima accion", dispatcher_state["last_action"])
    y = _put_panel_multiline(frame, x0 + 16, y, "Respuesta IA", bridge_state["last_response"])

    if bridge_state["last_error"]:
        y = _put_panel_multiline(frame, x0 + 16, y, "Error IA", bridge_state["last_error"])

    y += 8
    y = _put_panel_line(frame, x0 + 16, y, "Opciones:")
    for index, label in enumerate(dispatcher_state["option_labels"]):
        prefix = ">" if index == dispatcher_state["option_index"] else "-"
        color = (0, 220, 120) if index == dispatcher_state["option_index"] else (220, 220, 220)
        cv2.putText(
            frame,
            f"{prefix} {label}",
            (x0 + 24, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            color,
            1,
            cv2.LINE_AA,
        )
        y += 22

    # Punto reservado para una futura vista 3D local de partes robóticas.
    # Si luego se integra un renderer, aqui se podria consumir zoom/rotacion
    # y cargar un asset local o un enlace a un modelo, sin tocar captura ni IA.
    _put_panel_line(frame, x0 + 16, height - 18, "3D futuro: hook listo en overlay")


def _put_panel_line(frame, x: int, y: int, text: str) -> int:
    cv2.putText(
        frame,
        text,
        (x, y),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.48,
        (235, 235, 235),
        1,
        cv2.LINE_AA,
    )
    return y + 22


def _put_panel_multiline(frame, x: int, y: int, title: str, body: str) -> int:
    y = _put_panel_line(frame, x, y, f"{title}:")
    for line in textwrap.wrap(body or "-", width=40):
        y = _put_panel_line(frame, x + 8, y, line)
    return y + 4
