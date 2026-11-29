from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Filters:
    category: str | tuple[str, ...] | None = None
    colour: str | tuple[str, ...] | None = None
    size: str | tuple[str, ...] | None = None
    brand: str | None = None
    max_price: float | None = None

    def active(self) -> dict[str, Any]:
        return {key: value for key, value in asdict(self).items() if value is not None}


@dataclass
class StreamEvent:
    word: str
    text: str
    filters: Filters
    confidence: float
    searched: bool
    candidate_count: int
    preview: dict[str, Any] | None
    committed: bool
    reason: str
    corrections: int = 0


@dataclass
class Decision:
    product: dict[str, Any] | None
    filters: Filters
    confidence: float
    committed: bool
    verified: bool
    reason: str
    events: list[StreamEvent] = field(default_factory=list)
