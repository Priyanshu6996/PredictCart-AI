"""Small integration surface for the official evaluator once it is supplied.

Keep the competition's evaluator unmodified. Adapt its callback at one boundary:
feed_word(token) while it reveals the request and finish() at request end.
"""
from __future__ import annotations

from typing import Any

from .agent import StreamingIntentAgent


class EvaluatorAgent:
    def __init__(self, catalogue: list[dict[str, Any]]):
        self.agent = StreamingIntentAgent(catalogue)

    def reset(self) -> None:
        self.agent.reset()

    def feed_word(self, word: str) -> dict[str, Any]:
        event = self.agent.observe(word)
        return {"commit": event.committed, "product_id": event.preview.get("id") if event.committed and event.preview else None, "confidence": event.confidence, "filters": event.filters.active()}

    def finish(self) -> dict[str, Any]:
        decision = self.agent.finish()
        return {"product_id": decision.product.get("id") if decision.verified and decision.product else None, "verified": decision.verified, "filters": decision.filters.active()}
