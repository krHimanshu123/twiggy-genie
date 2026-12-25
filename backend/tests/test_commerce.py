def token(client, diet="veg", allergens=None, city="Bengaluru", budget=1000):
    response = client.post("/api/eval/token", json={"diet": diet, "allergens": allergens or [], "city": city, "budget": budget})
    assert response.status_code == 200
    return response.json()["token"]


def test_eval_token_and_profile_isolation(client):
    a, b = token(client), token(client, city="Mumbai")
    assert client.get("/api/profile", headers={"Authorization": f"Bearer {a}"}).json()["city"] == "Bengaluru"
    assert client.get("/api/profile", headers={"Authorization": f"Bearer {b}"}).json()["city"] == "Mumbai"


def test_safe_dish_and_confirmation_flow(client):
    t = token(client, diet="veg", allergens=["peanuts"], city="Bengaluru", budget=1000)
    h = {"Authorization": f"Bearer {t}"}
    results = client.post("/api/search", headers=h, json={"query": "dosa", "limit": 5}).json()["results"]
    assert results
    safe = next(x for x in results if x["safe_for_profile"])
    assert client.post("/api/cart/items", headers=h, json={"dish_id": safe["dish_id"], "quantity": 1}).status_code == 200
    preview = client.post("/api/orders/preview", headers=h)
    assert preview.status_code == 200
    placed = client.post("/api/orders", headers=h, json={"confirmation_id": preview.json()["confirmation_id"]})
    assert placed.status_code == 200
    assert client.post("/api/orders", headers=h, json={"confirmation_id": preview.json()["confirmation_id"]}).status_code == 409
