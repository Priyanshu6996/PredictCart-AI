# PredictCart AI - two-minute pitch script

## 0:00-0:12 - Introduction

Hello, we are presenting PredictCart AI, an anticipatory commerce agent for AgentX Challenge 1. It searches while the shopper is still forming the request and only commits when the result is safe.

## 0:12-0:35 - Problem

Shopping requests arrive one word at a time. A normal search engine waits for the complete sentence. If an agent acts too early, a later size, budget or correction can make its first result wrong. The challenge is to gain speed without sacrificing trust.

## 0:35-0:58 - Solution

PredictCart maintains structured filters for category, colour, size, brand and budget. It searches only when those filters change. A confidence gate blocks unsafe commitments, while corrections and late constraints trigger a new search. The final product must pass verification against the complete request.

## 0:58-1:35 - Demonstration setup

In the live demo, say: “I want new shoes for size seven or eight under five thousand.” PredictCart extracts running shoes, both sizes and the five-thousand-rupee budget, then returns 23 matching catalogue rows. Add: “make them white.” The agent updates the colour filter, searches again and verifies the revised result instead of keeping a stale answer.

## 1:35-2:00 - Evidence and close

On the supplied 300-request development set, PredictCart reached 83 percent accuracy with zero wrong commits. Its score was 32.1 against the 20-point baseline, using 1.70 searches per request. The core agent runs locally with no paid API. PredictCart shows that faster product discovery can remain cautious, auditable and affordable.

## Final one-minute live demo

After the slides, switch to Streamlit and demonstrate the request and correction above. End by showing the official evaluator summary. Keep the total video at or below three minutes.
