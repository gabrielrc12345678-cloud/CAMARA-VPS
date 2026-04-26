from __future__ import annotations

import queue
import threading
from dataclasses import dataclass
from typing import Any

from .simple_ai_client import SimpleVisionAssistant
from .app_types import ActionCommand


@dataclass
class BridgeState:
    enabled: bool
    busy: bool = False
    pending_requests: int = 0
    last_action: str = "Sin acciones."
    last_response: str = "La IA local se activara con un puño estable."
    last_error: str = ""
    last_prompt: str = ""


class LocalAIBridge:
    def __init__(self, enabled: bool):
        self._enabled = enabled
        self._assistant = None
        self._state = BridgeState(enabled=enabled)
        self._lock = threading.Lock()
        self._assistant_lock = threading.Lock()
        self._queue: queue.Queue[tuple[str, dict[str, Any]] | None] = queue.Queue()
        self._worker: threading.Thread | None = None
        self._closed = False
        if enabled:
            self._worker = threading.Thread(target=self._worker_loop, daemon=True)
            self._worker.start()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._worker is not None:
            self._queue.put(None)
            self._worker.join(timeout=2.0)
            self._worker = None

    def reset_feedback(self) -> None:
        with self._lock:
            self._state.last_action = "Feedback reiniciado."
            self._state.last_response = "La IA local se activara con un puño estable."
            self._state.last_error = ""
            self._state.last_prompt = ""

    def submit(self, command: ActionCommand, snapshot: dict[str, Any]) -> None:
        with self._lock:
            self._state.last_action = command.description

        if command.name == "query_status":
            self._set_response(self._build_status_message(snapshot))
            return

        if command.name in {
            "start_or_resume_task",
            "pause_task",
            "cancel_task",
            "next_task",
            "go_back",
            "select_target",
            "navigate_left",
            "navigate_right",
            "zoom_in",
            "zoom_out",
            "rotate_selection_cw",
            "rotate_selection_ccw",
            "enter_navigation_mode",
            "enter_notes_mode",
            "advance_option",
        }:
            self._set_response(self._build_local_feedback(command, snapshot))
            return

        if command.name == "trigger_ai_request":
            prompt = self._build_ai_prompt(snapshot)
            if not self._enabled:
                self._set_response(
                    "Modo vision activo: el gesto se reconocio, pero la IA local esta desactivada. "
                    "Ejecuta el modo combinado para enviar la peticion automatica."
                )
                return
            self._set_response("Peticion automatica enviada a la IA. Esperando respuesta...")
            self._enqueue_prompt(prompt, snapshot)

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            return {
                "enabled": self._state.enabled,
                "busy": self._state.busy,
                "pending_requests": self._state.pending_requests,
                "last_action": self._state.last_action,
                "last_response": self._state.last_response,
                "last_error": self._state.last_error,
                "last_prompt": self._state.last_prompt,
            }

    def _enqueue_prompt(self, prompt: str, snapshot: dict[str, Any]) -> None:
        with self._lock:
            self._state.pending_requests += 1
            self._state.last_prompt = prompt
            self._state.last_error = ""
        self._queue.put((prompt, snapshot))

    def _worker_loop(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                return

            prompt, snapshot = item
            with self._lock:
                self._state.busy = True

            try:
                assistant = self._get_assistant()
                response = assistant.process_user_text(prompt)
                self._set_response(response)
            except Exception as exc:
                with self._lock:
                    self._state.last_error = str(exc)
                    self._state.last_response = (
                        "La peticion a la IA fallo. Revisa OPENAI_API_KEY o la conectividad."
                    )
            finally:
                with self._lock:
                    self._state.busy = False
                    self._state.pending_requests = max(0, self._state.pending_requests - 1)

    def _get_assistant(self) -> SimpleVisionAssistant:
        assistant = self._assistant
        if assistant is not None:
            return assistant
        with self._assistant_lock:
            if self._assistant is None:
                self._assistant = SimpleVisionAssistant()
            return self._assistant

    def _set_response(self, message: str) -> None:
        with self._lock:
            self._state.last_response = message

    def _build_status_message(self, snapshot: dict[str, Any]) -> str:
        return (
            f"Estado actual: modo {snapshot['mode']}, tarea {snapshot['task_state']}, "
            f"opcion '{snapshot['selected_option']}', zoom {snapshot['zoom_level']:.1f}x, "
            f"rotacion {snapshot['rotation_deg']:.0f} grados."
        )

    def _build_local_feedback(self, command: ActionCommand, snapshot: dict[str, Any]) -> str:
        command_map = {
            "start_or_resume_task": "La tarea quedo en ejecucion.",
            "pause_task": "La tarea quedo en pausa.",
            "cancel_task": "La tarea activa se detuvo.",
            "next_task": "Se avanzo al siguiente paso.",
            "go_back": "Se regreso al paso anterior.",
            "select_target": "Objetivo actual seleccionado.",
            "navigate_left": f"Navegacion actual: '{snapshot['selected_option']}'.",
            "navigate_right": f"Navegacion actual: '{snapshot['selected_option']}'.",
            "zoom_in": f"Zoom ajustado a {snapshot['zoom_level']:.1f}x.",
            "zoom_out": f"Zoom ajustado a {snapshot['zoom_level']:.1f}x.",
            "rotate_selection_cw": f"Rotacion ajustada a {snapshot['rotation_deg']:.0f} grados.",
            "rotate_selection_ccw": f"Rotacion ajustada a {snapshot['rotation_deg']:.0f} grados.",
            "enter_navigation_mode": "Modo de navegacion activado.",
            "enter_notes_mode": "Modo de notas por dedos activado.",
            "advance_option": f"Opcion actual: '{snapshot['selected_option']}'.",
        }
        return command_map.get(command.name, command.description)

    def _build_ai_prompt(self, snapshot: dict[str, Any]) -> str:
        return (
            "Control por gestos local en laptop. "
            f"Modo actual: {snapshot['mode']}. "
            f"Estado de tarea: {snapshot['task_state']}. "
            f"Opcion seleccionada: {snapshot['selected_option']}. "
            f"Ultima accion local: {snapshot['last_action']}. "
            "Da una respuesta breve en espanol con la siguiente accion segura o una confirmacion clara."
        )
