# Twenty-minute walkthrough

| Minutes | Demonstrate |
|---|---|
| 0–3 | Follow a browser request through frontend/app/components/api.ts and next.config.ts to app/main.py. Explain how the same-origin rewrite reduces browser CORS problems. |
| 3–6 | In auth.py and models.py trace token subject, owned cart and confirmation snapshot. Compare profile fields with the expiring ordering context. |
| 6–9 | Show agent/service.py and the captured six-turn conversation. Compare the Gemini proposal with the actual tool. The server resolves “first” from previously returned IDs and asks for clarification on ambiguous quantity edits. |
| 9–12 | Open MCP Observatory and run scripts/mcp_smoke.py. Explain SDK initialization, validation, per-request Bearer context and how the app calls its own HTTP endpoint. |
| 12–15 | In services.py demonstrate a rejected allergy, the delivery-inclusive budget, closed restaurant handling, preview and conditional consume. Show the concurrent placement tests. |
| 15–17 | Follow simulator.py through a restart and cancellation. Explain the fixed 16-minute travel estimate and the distinction between estimated time and accelerated simulation. |
| 17–19 | Show the manifest, exact normalization, WebP audit and Playwright phone screenshots. Explain the mobile overflow regression. |
| 19–20 | Open EVAL_FAILURES.md. Discuss rate limits, impossible budgets, PostgreSQL and public deployment gates. |

Avoid claiming medical safety, full natural-language coverage or a deployed service. The chat progress stream reports server actions. It does not expose model reasoning.
