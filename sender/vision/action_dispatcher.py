from __future__ import annotations

from .config import VisionConfig
from .app_types import ActionCommand, GestureCandidate, GestureEvent


SAFE_ACTIVATION_GESTURES = {
    "fist",
    "open_palm",
    "pinch",
    "two_fingers",
    "thumb_up",
}


class ActionDispatcher:
    def __init__(self, config: VisionConfig):
        self._config = config
        self._mode = "idle"
        self._task_state = "idle"
        self._cursor = (0.5, 0.5)
        self._zoom_level = 1.0
        self._rotation_deg = 0.0
        self._option_labels = list(config.option_labels)
        self._option_index = 0
        self._last_action = "Esperando un gesto estable."

    def reset(self) -> None:
        self._mode = "idle"
        self._task_state = "idle"
        self._cursor = (0.5, 0.5)
        self._zoom_level = 1.0
        self._rotation_deg = 0.0
        self._option_index = 0
        self._last_action = "Estado reiniciado."

    def update(
        self,
        candidate: GestureCandidate | None,
        events: list[GestureEvent],
        frame_shape: tuple[int, int, int],
    ) -> list[ActionCommand]:
        self._update_cursor(candidate)
        commands: list[ActionCommand] = []

        for event in events:
            commands.extend(self._event_to_commands(event))

        if commands:
            self._last_action = commands[-1].description

        return commands

    def get_state(self) -> dict:
        return {
            "mode": self._mode,
            "task_state": self._task_state,
            "cursor": self._cursor,
            "zoom_level": self._zoom_level,
            "rotation_deg": self._rotation_deg,
            "selected_option": self.selected_option,
            "option_labels": list(self._option_labels),
            "option_index": self._option_index,
            "last_action": self._last_action,
            "finger_notes": dict(self._config.finger_notes),
            "safe_activation_gestures": sorted(SAFE_ACTIVATION_GESTURES),
            "unsafe_activation_gestures": [
                "pointing",
                "swipe_left",
                "swipe_right",
                "zoom_in",
                "zoom_out",
                "rotate_cw",
                "rotate_ccw",
            ],
        }

    @property
    def selected_option(self) -> str:
        return self._option_labels[self._option_index]

    def _event_to_commands(self, event: GestureEvent) -> list[ActionCommand]:
        commands: list[ActionCommand] = []

        # Traducimos gesto -> intencion y no gesto -> accion directa sobre la IA.
        # Eso mantiene desacoplada la vision del backend y permite cambiar
        # la forma de ejecutar comandos sin tocar la deteccion.
        if event.name == "fist":
            commands.append(
                ActionCommand(
                    name="trigger_ai_request",
                    description="Puño estable: activar una peticion automatica a la IA.",
                    safe=True,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "open_palm":
            previous_mode = self._mode
            self._mode = "idle"
            self._task_state = "cancelled"
            commands.append(
                ActionCommand(
                    name="cancel_task",
                    description=(
                        "Palma abierta estable: cancelar o detener la tarea activa."
                        if previous_mode == "idle"
                        else f"Palma abierta estable: salir de {previous_mode} y detener la tarea activa."
                    ),
                    safe=True,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "two_fingers":
            if self._mode == "idle":
                self._mode = "navigation"
                commands.append(
                    ActionCommand(
                        name="enter_navigation_mode",
                        description="Dos dedos estables: entrar al modo de navegacion.",
                        safe=True,
                        metadata=self.get_state(),
                    )
                )
            else:
                self._shift_option(1)
                commands.append(
                    ActionCommand(
                        name="advance_option",
                        description=f"Dos dedos estables: avanzar a la opcion '{self.selected_option}'.",
                        safe=True,
                        metadata=self.get_state(),
                    )
                )
            return commands

        if event.name == "thumb_up":
            if self._mode == "idle":
                self._mode = "notes"
                commands.append(
                    ActionCommand(
                        name="enter_notes_mode",
                        description="Pulgar estable: entrar al modo de notas por dedos.",
                        safe=True,
                        metadata=self.get_state(),
                    )
                )
            elif self._mode == "notes":
                self._task_state = "running"
                commands.append(
                    ActionCommand(
                        name="start_or_resume_task",
                        description="Pulgar estable: confirmar o reanudar la tarea actual.",
                        safe=True,
                        metadata=self.get_state(),
                    )
                )
            return commands

        if event.name == "pinch":
            if self._mode == "navigation":
                commands.extend(self._confirm_selected_option())
            else:
                commands.append(
                    ActionCommand(
                        name="query_status",
                        description="Pinza estable: consultar el estado actual sin abrir menus.",
                        safe=True,
                        metadata=self.get_state(),
                    )
                )
            return commands

        if event.name == "pointing" and self._mode == "notes":
            commands.append(
                ActionCommand(
                    name="select_target",
                    description="Indice estable: seleccionar el objetivo actual.",
                    safe=False,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "middle_up" and self._mode == "notes":
            self._task_state = "paused"
            commands.append(
                ActionCommand(
                    name="pause_task",
                    description="Dedo medio estable: pausar la tarea activa.",
                    safe=True,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "ring_up" and self._mode == "notes":
            commands.append(
                ActionCommand(
                    name="next_task",
                    description="Dedo anular estable: avanzar al siguiente paso.",
                    safe=False,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "pinky_up" and self._mode == "notes":
            commands.append(
                ActionCommand(
                    name="go_back",
                    description="Meñique estable: volver al paso anterior.",
                    safe=False,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "swipe_left" and self._mode == "navigation":
            self._shift_option(-1)
            commands.append(
                ActionCommand(
                    name="navigate_left",
                    description=f"Palma abierta moviendose a la izquierda: ir a '{self.selected_option}'.",
                    safe=False,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "swipe_right" and self._mode == "navigation":
            self._shift_option(1)
            commands.append(
                ActionCommand(
                    name="navigate_right",
                    description=f"Palma abierta moviendose a la derecha: ir a '{self.selected_option}'.",
                    safe=False,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "zoom_in" and self._mode == "navigation":
            self._zoom_level = min(2.5, self._zoom_level + 0.1)
            commands.append(
                ActionCommand(
                    name="zoom_in",
                    description=f"Mano arriba: zoom in a {self._zoom_level:.1f}x.",
                    safe=False,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "zoom_out" and self._mode == "navigation":
            self._zoom_level = max(0.6, self._zoom_level - 0.1)
            commands.append(
                ActionCommand(
                    name="zoom_out",
                    description=f"Mano abajo: zoom out a {self._zoom_level:.1f}x.",
                    safe=False,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "rotate_cw" and self._mode == "navigation":
            self._rotation_deg = (self._rotation_deg + 12.0) % 360.0
            commands.append(
                ActionCommand(
                    name="rotate_selection_cw",
                    description=f"Rotacion de muñeca: girar la logica de seleccion a {self._rotation_deg:.0f} grados.",
                    safe=False,
                    metadata=self.get_state(),
                )
            )
            return commands

        if event.name == "rotate_ccw" and self._mode == "navigation":
            self._rotation_deg = (self._rotation_deg - 12.0) % 360.0
            commands.append(
                ActionCommand(
                    name="rotate_selection_ccw",
                    description=f"Rotacion de muñeca: girar la logica de seleccion a {self._rotation_deg:.0f} grados.",
                    safe=False,
                    metadata=self.get_state(),
                )
            )
            return commands

        return commands

    def _confirm_selected_option(self) -> list[ActionCommand]:
        option = self.selected_option
        if option == "estado":
            return [
                ActionCommand(
                    name="query_status",
                    description="Pinza estable: confirmar consulta de estado.",
                    safe=True,
                    metadata=self.get_state(),
                )
            ]
        if option == "reanudar":
            self._task_state = "running"
            return [
                ActionCommand(
                    name="start_or_resume_task",
                    description="Pinza estable: confirmar reanudacion de la tarea.",
                    safe=True,
                    metadata=self.get_state(),
                )
            ]
        if option == "pausar":
            self._task_state = "paused"
            return [
                ActionCommand(
                    name="pause_task",
                    description="Pinza estable: confirmar pausa de la tarea.",
                    safe=True,
                    metadata=self.get_state(),
                )
            ]
        if option == "siguiente":
            return [
                ActionCommand(
                    name="next_task",
                    description="Pinza estable: confirmar avance al siguiente paso.",
                    safe=False,
                    metadata=self.get_state(),
                )
            ]
        return [
            ActionCommand(
                name="go_back",
                description="Pinza estable: confirmar regreso al paso anterior.",
                safe=False,
                metadata=self.get_state(),
            )
        ]

    def _shift_option(self, delta: int) -> None:
        self._option_index = (self._option_index + delta) % len(self._option_labels)

    def _update_cursor(self, candidate: GestureCandidate | None) -> None:
        if self._mode != "navigation" or candidate is None:
            return

        if candidate.name not in {"pointing", "pinch"} or not candidate.index_tip_norm:
            return

        target_x, target_y = candidate.index_tip_norm
        alpha = self._config.pointing_smoothing
        cursor_x = (1.0 - alpha) * self._cursor[0] + alpha * target_x
        cursor_y = (1.0 - alpha) * self._cursor[1] + alpha * target_y
        self._cursor = (
            max(0.0, min(1.0, cursor_x)),
            max(0.0, min(1.0, cursor_y)),
        )
