# Engineering Journal

## 2026-12-23

- Audited the extracted dataset and preserved it unchanged.
- Verified the existing FastAPI commerce services, MCP tool inventory, confirmation guardrails, and test layout before changing the UI.
- Removed the credential from `.env.example`; rotation is required because a credential should never live in a template or chat transcript.
- Added dotenv-backed Gemini/MCP configuration and an official MCP Streamable HTTP client path in the agent.
- Diagnosed the Uvicorn MCP smoke failure: an empty `initialize.params` packet did not satisfy the SDK's strict initialization schema. The compatibility bridge now supplies missing protocol metadata.
- Added context and safety snapshot endpoints for the product's signature surfaces.
- Replaced the single-page MVP presentation with a warm landing page and added the interactive workspace, auth screens, developer observatory, and trust lab.

## Verification policy

Only commands with captured output are recorded as verified. Gemini claims remain unverified until a newly rotated key is loaded locally and a real provider call succeeds.
