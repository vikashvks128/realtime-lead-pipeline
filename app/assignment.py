"""Round-robin assignment of leads to sales reps, backed by Redis so every
worker instance shares the same pointer."""
from typing import Protocol, Sequence


class Counter(Protocol):
    def incr(self, key: str) -> int: ...


def assign(redis: Counter, reps: Sequence[str], key: str = "rr:pointer") -> str:
    if not reps:
        raise ValueError("no sales reps configured")
    n = redis.incr(key)  # atomic in Redis, safe across workers
    return reps[(n - 1) % len(reps)]
