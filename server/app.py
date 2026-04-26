from __future__ import annotations

import os
import time

import cv2
import numpy as np
from flask import Flask, Response, jsonify, render_template
from dotenv import load_dotenv

from stream_state import StreamState
from ws_receiver import WsReceiver

load_dotenv()

app = Flask(__name__)
state = StreamState()

WS_HOST = os.getenv("WS_HOST", "0.0.0.0")
WS_PORT = int(os.getenv("WS_PORT", "8765"))
MJPEG_PUSH_FPS = max(2, int(os.getenv("MJPEG_PUSH_FPS", "15")))
_receiver = WsReceiver(state=state, host=WS_HOST, port=WS_PORT)
_receiver.start_in_background()


def _placeholder_frame() -> bytes:
    frame = np.zeros((540, 960, 3), dtype=np.uint8)
    cv2.rectangle(frame, (0, 0), (959, 539), (30, 30, 30), 2)
    cv2.putText(
        frame,
        "Esperando camara remota...",
        (250, 250),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        (220, 220, 220),
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        "Inicia sender/camera_sender.py en tu PC o Raspberry",
        (160, 300),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (160, 190, 255),
        2,
        cv2.LINE_AA,
    )
    ok, buffer = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
    if not ok:
        return b""
    return buffer.tobytes()


PLACEHOLDER_JPEG = _placeholder_frame()


def generate_frames():
    frame_interval = 1.0 / MJPEG_PUSH_FPS
    while True:
        frame = state.get_frame() or PLACEHOLDER_JPEG
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
        )
        time.sleep(frame_interval)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/video")
def video():
    response = Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


@app.route("/vision_status")
def vision_status():
    return jsonify(state.get_status())


if __name__ == "__main__":
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    port = int(os.getenv("FLASK_PORT", "8000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host=host, port=port, debug=debug, threaded=True)
