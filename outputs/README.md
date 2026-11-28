# Evaluation outputs

`official_dev_results.jsonl` is the per-request output from the unmodified supplied evaluator, run on all 300 public-development requests on 28 November 2026.

Observed result: 83.0% accuracy, zero wrong commits, 1.70 searches/request, and score 32.1. The official evaluator's baseline scored 20.0 on the same set. These are public-dev results only, not a prediction of hidden-set performance.

Reproduce from `starter_kit/ps1-anticipatory-commerce/`:

```powershell
python evaluate.py --agent ../../official_agent.py --log ../../outputs/official_dev_results.jsonl
```
