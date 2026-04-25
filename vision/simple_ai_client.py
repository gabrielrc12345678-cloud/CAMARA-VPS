from __future__ import annotations

import os
from collections import deque
from typing import Any, Deque

from openai import OpenAI


class SimpleVisionAssistant:
    """Cliente OpenAI mínimo para modo combinado sin depender de `ai/` ni `core/`."""

    def __init__(self, max_turns: int = 8) -> None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY no está definida.")
        self._client = OpenAI(api_key=api_key)
        self._history: Deque[dict[str, Any]] = deque(maxlen=max_turns)

    def process_user_text(self, user_text: str) -> str:
        self._history.append({"role": "user", "content": user_text})
        messages = [
            {
                "role": "system",
                "content": (
                    "Eres Gunter, asistente breve en español. "
                    "El usuario controla una interfaz por gestos; responde con la acción segura "
                    "o una confirmación clara. Sin emojis. Máximo 2–4 frases."
                ),
            },
            *list(self._history),
        ]
        completion = self._client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
        )
        raw = completion.choices[0].message.content
        reply = (raw or "").strip()
        self._history.append({"role": "assistant", "content": reply})
        return reply
