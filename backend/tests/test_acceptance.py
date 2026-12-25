import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select,func
from app.auth import issue_token
from app.core.config import settings
from app.db import SessionLocal
from app.models import Confirmation, Dish, Order, User, UserProfile
from app.services import safe_dish
from app.simulator import advance_order_if_due
from app.agent import service


def auth(client,**values):
    response=client.post("/api/eval/token",json=values).json()
    assert list(response)==["token"]
    return {"Authorization":"Bearer "+response["token"]}


def setup(client,quantity=1):
    h=auth(client)
    dish=client.post("/api/search",headers=h,json={"query":"dosa","limit":1}).json()["results"][0]
    assert client.post("/api/cart/items",headers=h,json={"dish_id":dish["dish_id"],"quantity":quantity}).is_success
    key=client.post("/api/orders/preview",headers=h).json()["confirmation_id"]
    return h,dish,key


def place(client,h,key,extra=False):
    return client.post("/api/orders",headers=h,json={"confirmation_id":key,"high_value_confirmed":extra})


def test_auth(client,monkeypatch):
    data={"email":uuid4().hex+"@test.invalid","password":"example1234","name":"Maya"}
    assert client.post("/api/auth/signup",json=data).is_success
    assert client.post("/api/auth/signup",json=data).status_code==409
    assert client.post("/api/auth/login",json=dict(data,password="no")).status_code==401
    t=client.post("/api/auth/login",json=data).json()["token"]
    assert client.get("/api/profile",headers={"Authorization":"Bearer "+t}).json()["name"]=="Maya"
    monkeypatch.setattr(service,"settings",settings)
    from app import auth as module
    from dataclasses import replace
    monkeypatch.setattr(module,"settings",replace(settings,access_token_minutes=-1))
    assert client.get("/api/profile",headers={"Authorization":"Bearer "+issue_token(1)}).status_code==401


def test_bad_metadata():
    for allergy,metadata in [(["tree nuts"],'["tree_nut"]'),(["milk","peanuts"],'["peanut"]'),([],None),([],"null"),([],"bad")]:
        assert not safe_dish(Dish(veg_type="veg",allergens=metadata),UserProfile(diet="veg",allergens=json.dumps(allergy)))[0]


def test_expired_cross_user_missing(client):
    h,d,key=setup(client)
    assert client.post("/api/orders",headers=h,json={}).status_code==422
    assert place(client,auth(client),key).status_code==409
    with SessionLocal() as db:
        db.get(Confirmation,key).expires_at=datetime.now(timezone.utc)-timedelta(minutes=1)
        db.commit()
    assert place(client,h,key).status_code==409


@pytest.mark.parametrize("same",[True,False])
def test_racing_requests(client,same):
    h,d,key=setup(client)
    second=key if same else client.post("/api/orders/preview",headers=h).json()["confirmation_id"]
    with ThreadPoolExecutor(2) as pool:
        statuses=list(pool.map(lambda k:place(client,h,k).status_code,[key,second]))
    assert sorted(statuses)==[200,409]
    assert len(client.get("/api/orders",headers=h).json())==1


def test_changed_price(client):
    h,d,key=setup(client)
    with SessionLocal() as db:
        item=db.get(Dish,d["dish_id"])
        original=item.price
        try:
            item.price+=Decimal("0.01")
            db.commit()
            assert place(client,h,key).status_code==409
        finally:
            item.price=original
            db.commit()


def test_high_value_and_ownership(client):
    h,d,key=setup(client,20)
    assert place(client,h,key).status_code==422
    order=place(client,h,key,True).json()
    path="/api/orders/"+order["order_id"]
    other=auth(client)
    for suffix in ["","/events"]:
        assert client.get(path+suffix,headers=other).status_code==404
    assert client.post(path+"/cancel",headers=other).status_code==404
    assert client.post(path+"/cancel",headers=h).json()["status"]=="CANCELLED"
    assert "CANCELLED" in client.get(path+"/events",headers=h).text
    assert client.post(path+"/cancel",headers=h).status_code==409


def test_restart_progression(client):
    h,d,key=setup(client)
    oid=place(client,h,key).json()["order_id"]
    with SessionLocal() as db:
        order=db.get(Order,oid)
        order.created_at=datetime.now(timezone.utc)-timedelta(hours=1)
        order.events[0].created_at=order.created_at
        db.commit()
        assert advance_order_if_due(db,order)
        assert [e.status for e in order.events]==["PLACED","ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED"]
        assert not advance_order_if_due(db,order)


def test_budget_quantity_and_menu(client):
    h,d,key=setup(client)
    menu=client.get("/api/restaurants/"+d["restaurant_id"]+"/menu",headers=h).json()
    row=next(x for x in menu["items"] if x["dish_id"]==d["dish_id"])
    assert row["eta_minutes"]==d["eta_minutes"]
    client.put("/api/profile",headers=h,json={"budget":int(d["price"])+40})
    for q in [0,True,-1,2,21]:
        assert client.patch("/api/cart/items/"+d["dish_id"],headers=h,json={"quantity":q}).status_code==422
    assert client.get("/api/cart",headers=h).json()["items"][0]["quantity"]==1
    assert client.post("/api/orders/preview",headers=h).is_success
    assert client.delete("/api/cart/items/"+d["dish_id"],headers=h).json()["items"]==[]


def test_trust_isolation(client):
    h,d,key=setup(client)
    with SessionLocal() as db: count=db.scalar(select(func.count(User.id)))
    assert all(c["passed"] for c in client.post("/api/trust",headers=h).json()["checks"])
    with SessionLocal() as db: assert db.scalar(select(func.count(User.id)))==count
    assert place(client,h,key).is_success


def test_chat_authority_and_provider_outage(client,monkeypatch):
    from dataclasses import replace
    monkeypatch.setattr(service,"settings",replace(settings,llm_provider="gemini",gemini_api_key="stub"))
    monkeypatch.setattr(service,"plan",lambda *a:({"name":"place_order","args":{"high_value_confirmed":True}},{}))
    h=auth(client)
    def chat(text,key=None):
        return client.post("/api/chat",headers=h,json={"text":text,"confirmation_id":key}).json()
    assert "?" in chat("Make it two")["message"]
    assert chat("Find dosa under 1000 without peanuts")["results"]
    assert "add_to_cart" in chat("Add the first one")["tool_calls"]
    assert chat("Isko do kar do")["context"]["temporary"]["quantity"]==2
    key=chat("Preview my order")["preview"]["confirmation_id"]
    assert not chat("order food",key).get("order")
    assert not chat("Yes, confirm",key).get("order")
    def offline(*args): raise TimeoutError()
    monkeypatch.setattr(service,"plan",offline)
    response=chat("Show my cart")
    assert response["provider"]=="local-safe" and response["provider_error"]=="TimeoutError"
    assert not client.get("/api/orders",headers=h).json()
    key=chat("Preview my order")["preview"]["confirmation_id"]
    assert chat("Yes, confirm",key)["order"]["status"]=="PLACED"
    assert not chat("Yes, confirm",key).get("order")
