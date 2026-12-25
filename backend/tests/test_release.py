from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from types import SimpleNamespace

import httpx
import pytest

from app.agent import service
from app.core.config import settings
from .test_acceptance import auth, setup, place


def test_evaluator_is_bearer_only(client, monkeypatch):
    from app import main
    monkeypatch.setattr(main, "hash_password", lambda _: pytest.fail("Evaluator allocated a password"))
    response = client.post("/api/eval/token", json={
        "diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500,
    })
    assert set(response.json()) == {"token"}
    headers = {"Authorization": "Bearer " + response.json()["token"]}
    email = client.get("/api/profile", headers=headers).json()["email"]
    assert client.post("/api/auth/login", json={"email": email, "password": "!"}).status_code == 401


def test_profile_and_address_revoke_preview(client):
    h,d,key=setup(client)
    assert client.put("/api/profile",headers=h,json={"allergens":["milk"]}).is_success
    assert place(client,h,key).status_code==409
    h,d,key=setup(client)
    assert client.post("/api/addresses",headers=h,json={"line1":"Demo Road","city":"Bengaluru",
        "postal_code":"560001","is_default":True,"lat":12.97,"lng":77.59}).is_success
    assert place(client,h,key).status_code==409
    assert client.post("/api/search",headers=h,json={"max_eta":1}).json()["results"]==[]


def test_concurrent_changes_and_stale_preview(client):
    h,d,key=setup(client)
    with ThreadPoolExecutor(2) as pool:
        statuses=list(pool.map(lambda _:client.post("/api/cart/items",headers=h,
            json={"dish_id":d["dish_id"],"quantity":1}).status_code,range(2)))
    assert statuses==[200,200]
    assert client.get("/api/cart",headers=h).json()["items"][0]["quantity"]==3
    assert place(client,h,key).status_code==409


def test_less_spicy_swap(client):
    h=auth(client,budget=2000)
    def chat(text):
        return client.post("/api/chat",headers=h,json={"text":text}).json()
    def cart():
        return client.get("/api/cart",headers=h).json()
    assert "?" in chat("Swap this for something less spicy")["message"]
    first=chat("Something spicy under 1500")["results"][0]
    assert first["spice_level"]>=3
    chat("Add the first one")
    chat("Make it two")
    before=cart()
    options=chat("Swap this for something less spicy")["results"]
    assert options and all(o["spice_level"]<first["spice_level"] for o in options)
    assert cart()==before
    assert chat("Swap first")["trace"][0]["ok"]
    assert cart()["items"][0]["dish_id"]==options[0]["dish_id"]
    assert cart()["items"][0]["quantity"]==2


@pytest.mark.parametrize("failure",[429,503,"timeout","malformed"])
def test_bounded_provider_errors(client,monkeypatch,failure):
    calls=[]
    h=auth(client)
    def respond(self,url,**kwargs):
        calls.append(1)
        if failure=="timeout": raise httpx.ReadTimeout("late")
        if failure=="malformed":
            return httpx.Response(200,request=httpx.Request("POST",url),
                json={"candidates":[{"content":{"parts":[{"functionCall":{"name":"view_cart","args":"bad"}}]}}]})
        return httpx.Response(failure,request=httpx.Request("POST",url))
    monkeypatch.setattr(service,"settings",replace(settings,llm_provider="gemini",gemini_api_key="stub"))
    monkeypatch.setattr(service,"httpx",SimpleNamespace(Client=type("MockClient",(httpx.Client,),{"post":respond}),
        RequestError=httpx.RequestError,HTTPStatusError=httpx.HTTPStatusError))
    monkeypatch.setattr(service,"time",SimpleNamespace(sleep=lambda _:None,time=service.time.time,monotonic=service.time.monotonic))
    out=client.post("/api/chat",headers=h,json={"text":"Show my cart"}).json()
    assert len(calls)==2 and out["provider"]=="local-safe" and out["provider_error"]
    assert out["tool_calls"]==["view_cart"]


def test_streams_disallow_proxy_transforms(client):
    h, _, key = setup(client)
    chat = client.post("/api/chat/stream", headers=h, json={"text": "Show my cart"})
    assert chat.status_code == 200
    order_id = place(client, h, key).json()["order_id"]
    assert client.post(f"/api/orders/{order_id}/cancel", headers=h).is_success
    events = client.get(f"/api/orders/{order_id}/events", headers=h)
    assert events.status_code == 200 and "CANCELLED" in events.text
    for stream in (chat, events):
        assert {"private", "no-store", "no-transform"} <= set(stream.headers["cache-control"].split(", "))


def test_mcp_transport_security(client):
    h={**auth(client),"Accept":"application/json, text/event-stream"}
    body={"jsonrpc":"2.0","id":1,"method":"tools/list"}
    assert client.post("/mcp",headers={**h,"Host":"wrong.invalid"},json=body).status_code==421
    assert client.post("/mcp",headers={**h,"Origin":"https://wrong.invalid"},json=body).status_code==403
    schemas=client.post("/mcp",headers=h,json=body).json()["result"]["tools"]
    assert len(schemas)==8 and all(t["outputSchema"]["properties"] for t in schemas)
