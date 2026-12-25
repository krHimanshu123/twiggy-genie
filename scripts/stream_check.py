"""Test streaming on the API and the Next.js proxy with a disposable order."""
import argparse
import asyncio
import json
import time
from urllib.parse import urlsplit

import httpx


def origin(value):
    url = urlsplit(value)
    local = url.hostname in {"127.0.0.1", "localhost", "::1"}
    if (not url.hostname or url.username is not None or url.password is not None
            or url.query or url.fragment or url.path not in {"", "/"}
            or not (url.scheme == "https" or local and url.scheme == "http")):
        raise argparse.ArgumentTypeError("Use an HTTPS or local origin without a path")
    return value.rstrip("/")


async def check(api, web):
    profile = {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}
    proxy = web + "/commerce"
    async with httpx.AsyncClient(timeout=70) as client:
        async def token():
            response = await client.post(api + "/api/eval/token", json=profile)
            return {"Authorization": "Bearer " + response.raise_for_status().json()["token"]}

        owner, other = await token(), await token()
        preflight = {"Access-Control-Request-Method": "POST",
                     "Access-Control-Request-Headers": "authorization,content-type"}
        for host in (web, "https://rejected.invalid"):
            result = await client.options(api + "/mcp", headers={**preflight, "Origin": host})
            assert result.headers.get("access-control-allow-origin") == (web if host == web else None)
        for base in (api, proxy):
            assert (await client.get(base + "/ready")).raise_for_status().json()["status"] == "ready"

        async with client.stream("POST", proxy + "/api/chat/stream", headers=owner,
                                 json={"text": "Find a vegetarian dosa under 500 without peanuts"}) as response:
            response.raise_for_status()
            assert response.headers["content-type"].startswith("application/x-ndjson")
            events = [json.loads(line) async for line in response.aiter_lines() if line]
        assert events[0].get("status") == "processing" and "reply" in events[-1]
        reply = events[-1]["reply"]
        assert any(event.get("tool") == "search_restaurants" for event in events)
        assert "".join(e.get("text", "") for e in events) == reply["message"]
        assert reply["results"], "No qualifying dish returned"

        async def post(path, body):
            result = await client.post(api + "/api/" + path, headers=owner, json=body)
            return result.raise_for_status().json()

        await post("cart/items", {"dish_id": reply["results"][0]["dish_id"], "quantity": 1})
        preview = await post("orders/preview", {})
        assert 0 < preview["total"] <= profile["budget"]
        order = await post("orders", {"confirmation_id": preview["confirmation_id"]})
        path = "/api/orders/" + order["order_id"] + "/events"
        stages = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]

        async def collect(base):
            assert (await client.get(base + path, headers=other)).status_code == 404
            start = time.monotonic()
            seen = []
            async with client.stream("GET", base + path, headers=owner) as response:
                response.raise_for_status()
                assert response.headers["content-type"].startswith("text/event-stream")
                async for line in response.aiter_lines():
                    if line.startswith("event:"):
                        assert line == "event: order_status"
                    if line.startswith("data:"):
                        row = json.loads(line[5:])
                        assert row["order_id"] == order["order_id"]
                        seen.append((row["status"], round(time.monotonic() - start, 2)))
            assert [stage for stage, _ in seen] == stages, seen
            if seen[-1][1] - seen[0][1] <= 1:
                encoding = response.headers.get("content-encoding", "identity")
                raise AssertionError(f"Buffered SSE from {base} ({encoding}) at {seen}")
            return seen

        direct, forwarded = await asyncio.gather(collect(api), collect(proxy))
        print(json.dumps({"api": api, "web": web, "provider": reply["provider"],
                          "chat_events": len(events), "cors": True, "cross_user": 404,
                          "direct_seconds": direct, "proxy_seconds": forwarded}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", type=origin, required=True)
    parser.add_argument("--web", type=origin, required=True)
    args = parser.parse_args()
    asyncio.run(check(args.api, args.web))
