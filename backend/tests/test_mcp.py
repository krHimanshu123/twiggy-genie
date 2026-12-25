def test_mcp_initialize_and_tools(client):
    t = client.post("/api/eval/token", json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500}).json()["token"]
    h = {"Authorization": f"Bearer {t}", "Accept": "application/json, text/event-stream"}
    init = client.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"pytest","version":"1"}}})
    assert init.status_code == 200 and init.json()["result"]["serverInfo"]["name"] == "Twiggy Genie"
    tools = client.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"}).json()["result"]["tools"]
    assert {x["name"] for x in tools} == {"search_restaurants", "get_menu", "add_to_cart", "view_cart", "preview_order", "place_order", "track_order", "cancel_order"}


def test_mcp_rejects_missing_and_invalid_auth(client):
    missing = client.post("/mcp", json={"jsonrpc":"2.0","id":1,"method":"initialize","params":{}})
    invalid = client.post("/mcp", headers={"Authorization":"Bearer invalid"}, json={"jsonrpc":"2.0","id":1,"method":"initialize","params":{}})
    assert missing.status_code == 401
    assert invalid.status_code == 401
