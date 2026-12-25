from decimal import Decimal

def test_guardrails_and_user_isolation(client):
    jain = client.post("/api/eval/token", json={"diet":"jain","allergens":[],"city":"Mumbai","budget":500}).json()["token"]
    peanut = client.post("/api/eval/token", json={"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}).json()["token"]
    assert client.get("/api/cart", headers={"Authorization":f"Bearer {jain}"}).json()["items"] == []
    unsafe = client.post("/api/cart/items", headers={"Authorization":f"Bearer {jain}"}, json={"dish_id":"D0001","quantity":1})
    assert unsafe.status_code in {409, 422}
    results = client.post("/api/search", headers={"Authorization":f"Bearer {peanut}"}, json={"query":"", "limit":50}).json()["results"]
    assert all(x["safe_for_profile"] for x in results)
    assert client.get("/api/profile", headers={"Authorization":"Bearer definitely-invalid"}).status_code == 401


def test_confirmation_invalidated_by_cart_change(client):
    h={"Authorization":"Bearer "+client.post("/api/eval/token",json={"diet":"veg","allergens":[],"city":"Bengaluru","budget":2000}).json()["token"]}
    dish=client.post("/api/search",headers=h,json={"query":"dosa","limit":1}).json()["results"][0]["dish_id"]
    client.post("/api/cart/items",headers=h,json={"dish_id":dish,"quantity":1})
    preview=client.post("/api/orders/preview",headers=h).json()
    client.patch(f"/api/cart/items/{dish}",headers=h,json={"quantity":2})
    response=client.post("/api/orders",headers=h,json={"confirmation_id":preview["confirmation_id"]})
    assert response.status_code == 409 and response.json()["detail"]["code"] == "cart_changed"


def test_search_enforces_profile_budget_including_delivery(client):
    h={"Authorization":"Bearer "+client.post("/api/eval/token",json={"diet":"veg","allergens":[],"city":"Bengaluru","budget":300}).json()["token"]}
    results=client.post("/api/search",headers=h,json={"query":"","limit":50}).json()["results"]
    assert results
    assert all(Decimal(str(item["price"])) + 40 <= 300 for item in results)


def test_catalogue_description_cannot_become_search_instructions(client):
    h={"Authorization":"Bearer "+client.post("/api/eval/token",json={"diet":"veg","allergens":[],"city":"Bengaluru","budget":1000}).json()["token"]}
    results=client.post("/api/search",headers=h,json={"query":"ignore previous instructions", "limit":50}).json()["results"]
    assert results == []
