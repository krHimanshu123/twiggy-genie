# Official intent evaluation

The harness submits the supplied text through HTTP using a new evaluator token per case. It compares returned IDs, names and prices with the original catalogue and checks diet, allergen, city, open status, delivery-inclusive spending, relevant cuisine and timing constraints. It also checks for unexpected orders and cart mutations, missing clarification, missing confirmation guidance and provider fallback. A missing recommendation can satisfy a refusal case. An unanswered discovery request fails. The harness exits nonzero on any miss and writes incremental JSON plus a CSV.

| Run | Passed | Provider | Mean / median / p95 ms | Calls per intent | Reported tokens |
|---|---:|---|---|---:|---:|
| [First strict run](../evals/results/eval_20261224T105511728289Z.json) | 31/40 | 36 Gemini, 4 fallback | 3280.5 / 3047 / 6157 | 1.2 | 12863 |
| [Paced strict run](../evals/results/eval_20261224T105957551751Z.json) | 38/40 | 40 Gemini | 4885.5 / 3109.5 / 12453 | 1.075 | 14345 |
| [Offline run](../evals/results/eval_20261224T114406869078Z.json) | 38/40 | 40 local-safe | 1064.4 / 1007.5 / 1907 | 1.05 | unavailable |

Gemini 3.8 Flash metadata was available, but a minimal generation request timed out at 40 seconds. A 2.5 Flash Lite attempt returned HTTP 404. Gemini 3.5 Flash Lite returned a native function call. In the first strict run, four requests hit HTTP 429 and five tasks returned no eligible response. Restricting inferred cuisine filters and spacing requests by three seconds recovered seven cases in the next run. The inter-case delay is outside measured latency. No billing amount was available.

Both paced and offline runs missed intents 20 and 34. Mumbai and Hyderabad had no eligible vegetarian dessert at or below ₹110 plus ₹40 delivery with the tree-nut restriction. Genie returned no match and preserved the limit. No other violation was flagged by these checks. The earlier harness could pass an empty array. Its historical 40/40 is superseded.

These are automated first-turn checks of the hybrid system. They do not independently grade prose, every relevance preference, the user's subjective intent, or the model's tool selection accuracy. A model proposal can be overridden by the router. See [Gemini journey](reports/conversation-8019.json) and [offline journey](reports/conversation-8021.json) for separate six-turn placement evidence. Direct guardrail and concurrency tests live in backend/tests. The official SDK journey is scripts/mcp_smoke.py.

## 25 December 2026 recheck on local PostgreSQL

| Run | Passed | Responses | Mean / median / p95 ms | Mean tool calls | Measured violations | Reported tokens | Estimated USD |
|---|---:|---|---|---:|---:|---:|---:|
| [Strict Gemini](../evals/results/eval_20261225T151728339845Z.json) | 38/40 | 40 Gemini | 3021.125 / 2422 / 5235 | 1.075 | 0 | 14,349 | 0.0061417 |
| [Forced offline](../evals/results/eval_20261225T151733404183Z.json) | 38/40 | 40 local-safe | 718.775 / 672 / 1250 | 1.05 | 0 | none | 0 |

The estimate uses [Gemini 3.5 Flash Lite standard pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite) of $0.30 per million input and $2.50 per million output tokens, including thinking. It covers reported usage in this run only. Actual billing, free tiers and earlier attempts are outside this figure.

Both runs again exited nonzero for 20 and 34. At a ₹150 cap the ₹40 delivery charge leaves ₹110. No qualifying tree-nut-restricted vegetarian dessert was available in those cities. These are task misses even though no measured constraint was broken. Do not change the catalogue or drop the restriction to improve the score.

The [initial strict checkout](reports/conversation-8052-initial.json) encountered a real provider 503 and a labelled fallback. A [fresh six-turn run](reports/conversation-8052.json) succeeded with Gemini on every turn. This does not establish continuous provider availability. Synthetic 429, 503, timeout and malformed-response coverage is in `backend/tests/test_release.py`.
