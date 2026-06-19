from collections import deque
from typing import Literal


class SessionMemory:
    def __init__(self, window: int = 20):
        self._window = window
        self._messages: deque[dict] = deque(maxlen=window)

    def add(self, role: Literal["user", "assistant"], content: str) -> None:
        self._messages.append({"role": role, "content": content})

    def get_messages(self) -> list[dict]:
        return list(self._messages)

    def clear(self) -> None:
        self._messages.clear()
