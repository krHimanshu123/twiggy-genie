# Engineering Audit

Updated: 2026-12-23

## Current state

Twiggy Genie is a FastAPI + SQLAlchemy commerce backend, an official MCP SDK Streamable HTTP server, a provider-aware agent boundary, and a Next.js frontend. `twiggy_genie_v1/` remains the immutable source dataset.

## Findings and disposition

| Priority | Finding | Disposition |
| --- | --- | --- |
| Critical | A Gemini-looking credential had been committed to `.env.example`. | Removed from the file. The credential must be revoked/rotated because it was exposed during development. |
| High | Agent tool execution could use direct Python functions. | Streamable HTTP is now the default agent transport; direct invocation remains only when `MCP_TRANSPORT` is explicitly changed for isolated tests. |
| High | MCP `initialize` with empty params produced no SDK response under Uvicorn. | The `/mcp` compatibility bridge fills protocol metadata for malformed hand-written smoke requests; normal MCP clients send their own metadata. |
| High | Frontend was a single-page MVP. | Added a premium landing page, authenticated signup/login, interactive workspace, developer portal, and trust lab. |
| Medium | Local development uses SQLite. | PostgreSQL-compatible configuration remains documented; production verification still requires a provisioned database. |
| Medium | Browser automation was initially unavailable in the environment. | Playwright Chromium is now installed; rendered landing, workspace, MCP Observatory, chat, cart, preview, and order-confirmation flows were captured and verified locally. |

## Guardrail review

Commerce decisions remain in `backend/app/services.py`. Prices are represented with `Decimal` in the service layer, catalogue descriptions are treated as data, identity comes from the Bearer token, and placement requires a fresh cart-version-bound preview. The MCP server exposes exactly eight tools and delegates to those same services.

## Remaining external verification

1. Gemini multi-turn testing was completed locally using 3.5 Flash Lite. Recheck quota and model availability on the deployed host.
2. Run PostgreSQL checks against the deployment target.
3. Repeat Playwright checks against the deployed HTTPS URL.
