# PredictCart AI - one-page architecture note

## Goal

Return a correct catalogue product before a shopper finishes typing when evidence is strong; otherwise wait. The design treats a wrong commitment as worse than a missed opportunity for earliness.

```text
word stream -> normalise/tokenise -> belief state -> cached local search -> confidence gate -> preview / commit
                                             |                                  |
                                             +---- correction + late filters ----+
                                                                            -> final verification
```

## Components

**Streaming parser.** Each word updates a `Filters` object: category, colour, size, brand and maximum price. It accepts numeric and word budgets plus a small Hindi-English colour/budget lexicon. Values are right-biased, so a later colour replaces an earlier one while preserving other filters. Negative brands are excluded.

**Belief state and correction handler.** The stream history is retained and reparsed, avoiding irreversible extraction errors. Correction markers (`no`, `instead`, `rather`, `except`) lower confidence and block early commitment for that request. A late filter causes a new search and invalidates any incompatible preview.

**Catalogue adapter and retrieval.** CSV rows are canonicalised so common official field variants work without changing core logic. Search intersects known categorical filters and applies the budget. It executes only when the effective filter state changes; this is the primary wasted-search control.

**Risk gate.** A preview is shown for a unique result. An early commit additionally requires multiple observed signals, a brand or budget anchor, no correction, and confidence at least 0.88. Confidence combines evidence specificity, candidate uniqueness and state stability. These conservative defaults are deliberately tunable against the public dev set.

**Final verifier.** At end-of-stream, the agent reruns the full filter search. It returns a product only if exactly one result satisfies every final constraint; otherwise it returns no product. This is the boundary used by the official-evaluator adapter.

## Interfaces and evaluation

`StreamingIntentAgent.observe(word)` returns the trace needed for a live demo. `finish()` emits the final verified decision. `EvaluatorAgent` provides `reset`, `feed_word`, and `finish` as a narrow integration point; its mapping must be aligned with the supplied `evaluate.py` without modifying that script. The diagnostic runner records verified-unique rate, searches/request and commit timing, but never labels those diagnostics as an official score.

## Cost and scale

Core inference is local Python plus indexed/filterable CSV data: no required paid model or network call. For production, replace linear local search with an indexed catalogue service and retain the same confidence/final-verification contract. Logging contains structured decisions rather than raw customer data where privacy policy requires it.
