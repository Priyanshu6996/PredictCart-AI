# PredictCart AI

PredictCart AI is a streaming shopping-intent agent for AgentX Challenge 1. It reads a request word-by-word, predicts structured filters, searches before the request is complete, and makes a conservative early commitment only when the candidate is safe.

## What it does

- Extracts category, colour, size, brand and budget from partial text.
- Supports alternatives such as `black or white` and searches both values.
- Understands spoken size alternatives such as `size seven or eight`.
- Understands replacements such as `black - no wait, white` and `not nike`.
- Runs an inexpensive search only when effective filters change.
- Uses a reversible preview while typing; a commit requires strong confidence, a unique candidate, and final verification.
- Supports English number words and a small Hindi-English vocabulary.
- Accepts continuous browser speech recognition in the Streamlit demo; interim words immediately update the same agent used by typed requests.

## Quick start

```powershell
python -m pip install -r requirements.txt
python -m predictcart.cli --catalogue data/catalogue.csv --text "black running shoes size 9 under 2000"
streamlit run app.py
pytest -q
```

In the demo, upload the official catalogue and press **Start speaking**. Chrome or Edge supplies interim speech-recognition results while you talk. Each updated transcript is immediately reparsed and searched; **Stop** finalizes the utterance. The transcript remains editable, and typed input continues to work when browser speech recognition is unavailable.

The browser can return several possible transcriptions. PredictCart uses known catalogue colours, categories, brands, and sizes to prefer the most relevant phrase. On Chrome 139+, it attempts on-device recognition first and downloads a language pack on the first use; older browsers fall back to the online browser service. Accuracy still depends on the microphone, background noise, and selected language.

`data/` is intentionally empty. Put the official `catalogue.csv` and `dev.jsonl` there after downloading the starter kit. Do not commit a competition dataset unless its licence permits it.

## Official evaluator integration

The official starter kit is retained in `starter_kit/ps1-anticipatory-commerce/`. The submission entry point is [official_agent.py](official_agent.py), which implements the evaluator's required `Agent` class.

1. Open `starter_kit/ps1-anticipatory-commerce/`.
2. Run `python evaluate.py --agent ../../official_agent.py --log ../../outputs/official_dev_results.jsonl`.
3. Preserve the log and the console output with the unmodified official evaluator as the authoritative public-dev result.

Public-dev result, generated on 28 November 2026 with the supplied unmodified evaluator: **83.0% accuracy**, **zero wrong commits**, **1.70 searches/request**, and a **32.1 score** (baseline: 20.0). This is not a hidden-set claim. A deterministic 57-request held-out slice produced 89.5% accuracy with zero wrong commits. The calibrated gate makes an early commitment only after a unique, anchored result clears the confidence threshold.

## Safety policy

An early commit requires one exact candidate, every known filter matched, no correction, and confidence above the configured threshold. At stream end, final verification is mandatory. If constraints conflict or the result is ambiguous, the agent returns no product rather than guessing.
