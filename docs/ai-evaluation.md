# AI Evaluation

Run:

make eval # or: cd apps/api && python -m app.evals.run
text

Output: `eval_results.json` — 20 scenarios with pass/fail, latency, tokens, cost.

MockProvider is deterministic → CI can gate on results. For real-model
behavior set `AI_PROVIDER=openai` and `OPENAI_API_KEY`, then re-run.
