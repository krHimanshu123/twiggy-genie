# Research Notes

Updated: 2026-12-23

Twiggy Genie uses a small set of stable, primary references rather than copying a generic chat-commerce pattern.

## References

- [Model Context Protocol specification](https://modelcontextprotocol.io/specification/2025-03-26): transport, initialization, tool discovery, and tool invocation are separate protocol steps.
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk): the backend uses the SDK's Streamable HTTP server and the agent uses its HTTP client session.
- [Gemini API function calling](https://ai.google.dev/gemini-api/docs/get-started): Gemini receives explicit function declarations and returns function calls that are executed by the MCP client boundary.
- [FastAPI documentation](https://fastapi.tiangolo.com/): dependency injection and typed request boundaries shape the protected API.
- [Next.js documentation](https://nextjs.org/docs): the frontend separates server-rendered marketing surfaces from the client-side workspace.

## Product insight

Food ordering is a constrained decision problem, not just a recommendation problem. People need to know why an item fits, what could make it unsafe, and exactly what will happen before money or fulfilment state changes. The product therefore puts the Context Lens, Why This Dish, Safety Shield, and confirmation preview next to the conversation rather than hiding them in a transcript.

## Design implication

The model may interpret language and choose a tool, but the backend owns compatibility, price, availability, ownership, cart version, and confirmation. This keeps the experience warm while keeping consequential state deterministic.
