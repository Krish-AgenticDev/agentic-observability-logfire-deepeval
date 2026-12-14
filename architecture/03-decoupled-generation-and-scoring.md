# 03 — Decoupled Generation & Scoring Strategy

Running live agent generation and 70B LLM-as-a-Judge scoring in a single synchronous loop conflates rate-limit throttling with agent bugs. Splitting execution into serialized JSON handoffs (`verified_benchmarks.json` → `synthesized_runs.json` → `reliability_scorecard.md`) allows:

- Re-scoring identical agent runs under updated DeepEval rubrics at zero agent/search cost.
- Instantiating clean `ObservableItineraryOrchestrator()` state per benchmark destination so prior trip contexts never pollute subsequent cities.
