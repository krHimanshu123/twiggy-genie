# Design Decisions

## 1. Warm editorial identity

The visual system uses a warm orange, off-white, ink, and green safety palette. It differentiates the product from a dark generic AI dashboard and makes food feel human without weakening the safety surface.

## 2. Conversation plus evidence

The workspace pairs chat with the Context Lens, recommendation cards, live MCP trace, cart, and Safety Shield. A user can inspect the evidence behind a recommendation without leaving the flow.

## 3. Explicit confirmation is a state transition

Preview creates a single-use confirmation tied to the cart version and total. Placement accepts only that confirmation and the authenticated owner. The UI labels preview and placement as different actions.

## 4. MCP is an actual boundary

The agent's default path uses the official Streamable HTTP MCP client against `/mcp`. The service layer remains the commerce source of truth, but the agent does not bypass the protocol in normal operation.

## 5. Honest degradation

If Gemini is not configured or fails, the agent returns a discovery-only local-safe response. It never claims that a tool ran, an order was placed, or live provider reasoning happened when it did not.

## 6. Demo usability without unsafe impersonation

`/app` creates an isolated evaluator account when no token exists. This makes the demo immediately usable while preserving authenticated ownership and keeping the demo token in browser storage rather than embedding a shared user.
