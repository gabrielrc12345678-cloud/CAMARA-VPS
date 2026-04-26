from __future__ import annotations

import os
from typing import TYPE_CHECKING

import cv2

from .config import VisionConfig

if TYPE_CHECKING:
    import numpy as np


class LocalCameraCapture:
    def __init__(self, config: VisionConfig):
        self._config = config
        self._active_camera_index = config.camera_index
        self._capture = self._open_capture()

    def _open_capture(self):
        backend_candidates = []
        if os.name == "nt" and hasattr(cv2, "CAP_DSHOW"):
            backend_candidates.append(cv2.CAP_DSHOW)
        backend_candidates.append(0)
        camera_indices = [self._config.camera_index] + [
            idx for idx in range(4) if idx != self._config.camera_index
        ]

        # La captura se mantiene local porque es la ruta mas estable en laptop:
        # menos latencia, menos puntos de fallo y sin depender de red o navegador.
        # Probamos primero DSHOW en Windows y, si falla, volvemos al backend
        # general para no bloquear el sistema por una sola opcion de driver.
        for camera_index in camera_indices:
            for backend in backend_candidates:
                capture = cv2.VideoCapture(camera_index, backend)
                if not capture.isOpened():
                    capture.release()
                    continue
                capture.set(cv2.CAP_PROP_FRAME_WIDTH, self._config.frame_width)
                capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self._config.frame_height)
                capture.set(cv2.CAP_PROP_FPS, self._config.target_fps)
                capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                self._active_camera_index = camera_index
                return capture

        raise RuntimeError(
            "No se pudo abrir una camara local en los indices 0-3. "
            "Prueba permisos del sistema o una webcam externa."
        )

    def read(self) -> "np.ndarray | None":
        cap = self._capture
        if cap is None:
            return None
        ok, frame = cap.read()
        if not ok or frame is None:
            return None
        if self._config.flip_horizontal:
            frame = cv2.flip(frame, 1)
        return frame

    def release(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None

    def __enter__(self) -> "LocalCameraCapture":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()
