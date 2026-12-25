# MCP setup

The local endpoint is http://127.0.0.1:8001/mcp. Use the backend HTTPS origin after deployment. A browser GET without authentication should return 401. Use the official Streamable HTTP client with a Bearer header.

```powershell
$body = @{diet="veg";allergens=@("peanut");city="Bengaluru";budget=500} | ConvertTo-Json
$token = (Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/api/eval/token -ContentType application/json -Body $body).token
```

Configure the client header as Authorization with value Bearer followed by a space and the token. Keep that token private. Each evaluator token creates a new user.

```powershell
.venv/Scripts/python.exe scripts/mcp_smoke.py --base-url http://127.0.0.1:8001
```

In an external client set the Streamable HTTP URL to the API origin plus `/mcp`. Supply `Authorization: Bearer <token>` for each request. Keep the token private. The evaluator endpoint returns only the token field. Each request creates a separate, password-disabled user. Omit trailing slashes from the endpoint.

The smoke script obtains its own tokens, checks unauthenticated rejection and tests veg, jain, eggetarian and nonveg. It uses the [official Python SDK](https://github.com/modelcontextprotocol/python-sdk) to initialize a session, list tools, inspect typed input and output schemas and verify structured tool results. It invokes search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order and cancel_order. The order is simulated. The script exercises invalid, unsafe, stale and repeated calls. See [tool discovery and invocation](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) and `backend/app/mcp/contracts.py`.

For HTTP 421 check the exact API hostname in the configured MCP host list. For an Origin rejection check the frontend HTTPS origin. Keep host validation enabled. A browser GET alone cannot establish protocol compatibility.
