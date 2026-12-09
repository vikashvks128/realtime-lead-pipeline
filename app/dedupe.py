"""Duplicate detection: the same phone within the window is the same lead."""
from typing import Protocol

WINDOW_SECONDS = 7 * 24 * 3600


class SetNX(Protocol):
    def set(self, key: str, value: str, nx: bool = ..., ex: int = ...) -> bool | None: ...


def is_duplicate(redis: SetNX, phone: str, lead_id: str) -> bool:
    # SET NX returns None when the key already exists -> duplicate
    created = redis.set(f"lead:phone:{phone}", lead_id, nx=True, ex=WINDOW_SECONDS)
    return not created
