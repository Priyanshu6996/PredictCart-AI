from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .models import Decision, Filters, StreamEvent
from .parser import IntentParser
from .search import canonicalise_catalogue, search


@dataclass(frozen=True)
class AgentConfig:
    commit_threshold: float = 0.88
    min_signals: int = 2


class StreamingIntentAgent:
    def __init__(self, catalogue: list[dict[str, Any]], config: AgentConfig | None = None):
        self.catalogue = canonicalise_catalogue(catalogue)
        self.parser = IntentParser(self.catalogue)
        self.config = config or AgentConfig()
        self.reset()

    def reset(self) -> None:
        self.words: list[str] = []
        self.events: list[StreamEvent] = []
        self.last_filters = Filters()
        self.last_results: list[dict[str, Any]] = []
        self.committed: dict[str, Any] | None = None

    def observe(self, word: str) -> StreamEvent:
        self.words.append(word)
        filters, corrections = self.parser.parse(" ".join(self.words))
        searched = filters != self.last_filters and bool(filters.active())
        if searched:
            self.last_results = search(self.catalogue, filters)
        confidence = self._confidence(filters, self.last_results, corrections)
        preview = self.last_results[0] if len(self.last_results) == 1 else None
        safe = preview is not None and confidence >= self.config.commit_threshold and corrections == 0
        if safe and self.committed is None:
            self.committed = preview
        reason = "committed" if safe else self._reason(filters, confidence, corrections)
        event = StreamEvent(word, " ".join(self.words), filters, confidence, searched, len(self.last_results), preview, safe, reason, corrections)
        self.events.append(event)
        self.last_filters = filters
        return event

    def finish(self) -> Decision:
        filters, _ = self.parser.parse(" ".join(self.words))
        final = search(self.catalogue, filters)
        product = self.committed if self.committed in final else (final[0] if len(final) == 1 else None)
        verified = product is not None and product in final
        return Decision(product, filters, self.events[-1].confidence if self.events else 0.0, self.committed is not None and verified, verified, "verified" if verified else "no safe unique result", list(self.events))

    def run(self, text: str) -> Decision:
        self.reset()
        for word in text.split():
            self.observe(word)
        return self.finish()

    def _confidence(self, filters: Filters, results: list[dict[str, Any]], corrections: int) -> float:
        signals = len(filters.active())
        # A price or brand anchor materially reduces the risk that an omitted late
        # constraint invalidates a seemingly unique result.
        anchored = filters.max_price is not None or filters.brand is not None
        if signals < self.config.min_signals or not anchored or not results:
            return 0.0
        specificity = min(0.30, signals * 0.09)
        uniqueness = 0.62 if len(results) == 1 else max(0.0, 0.25 - 0.03 * len(results))
        stability = 0.08 if filters == self.last_filters else 0.02
        return max(0.0, min(1.0, specificity + uniqueness + stability - (0.35 if corrections else 0.0)))

    def _reason(self, filters: Filters, confidence: float, corrections: int) -> str:
        if corrections:
            return "wait: correction requires re-validation"
        if not filters.active():
            return "wait: no usable constraint"
        if len(self.last_results) != 1:
            return f"wait: {len(self.last_results)} candidates"
        return f"wait: confidence {confidence:.2f} below threshold"
