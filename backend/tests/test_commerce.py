def token(client, diet="veg", allergens=None, city="Bengaluru", budget=1000):
    response = client.post("/api/eval/token", json={"diet": diet, "allergens": allergens or [], "city": city, "budget": budget})
    assert response.status_code == 200
    return response.json()["token"]


def test_eval_token_and_profile_isolation(client):
    a, b = token(client), token(client, city="Mumbai")
    assert client.get("/api/profile", headers={"Authorization": f"Bearer {a}"}).json()["city"] == "Bengaluru"
    assert client.get("/api/profile", headers={"Authorization": f"Bearer {b}"}).json()["city"] == "Mumbai"


def test_grouped_search_keeps_sellers_and_orderable_price_choices(client):
    headers = {"Authorization": f"Bearer {token(client, budget=500)}"}

    def search(query, **filters):
        response = client.post("/api/search", headers=headers, json={
            "query": query, "group_by_dish": True, **filters})
        assert response.status_code == 200
        return response.json()

    card, = search("Masala Dosa")["results"]
    offers = card["options"]
    assert {i["restaurant_id"] for i in offers} == {"R001", "R085"}
    assert len(offers) == len({(i["restaurant_id"], i["price"]) for i in offers})
    assert {i["price"] for i in offers} == {272, 286, 341, 343, 409}
    filtered, = search("Masala Dosa", max_price=300, sort="price")["results"]
    assert [i["price"] for i in filtered["options"]] == [272, 286]
    assert len(search("Noodles")["results"]) == 1
    assert len(search("Paneer")["results"]) == 3
    for query in ("Biryani", "Thali"):
        missing = search(query)
        assert not missing["results"] and missing["other_cities"]
        assert "Bengaluru" not in missing["other_cities"]
        assert not search(query, max_price=1)["other_cities"]
    assert not search("unknown dish")["other_cities"]
    assert client.get("/api/profile", headers=headers).json()["city"] == "Bengaluru"


def test_search_deduplicates_only_same_dish_and_price(client):
    headers = {"Authorization": f"Bearer {token(client)}"}

    def search(query, **filters):
        response = client.post("/api/search", headers=headers, json={"query": query, **filters})
        assert response.status_code == 200
        return response.json()

    exact = search("  Masala   DOSA  ")
    assert set(exact["restaurant_dishes"]) == {"R001", "R085"}
    assert {d["dish_name"].split(" (")[0] for d in exact["results"]} == {"Masala Dosa"}
    assert sorted(d["price"] for d in exact["results"]) == [272, 286, 341, 343, 409]
    limited = search("masala dosa", sort="price", limit=3)
    assert [d["price"] for d in limited["results"]] == [272, 286, 341]
    assert not search("Masala Dosa", max_price=271)["results"]

    broad = search("dosa", limit=50)
    offers = [(d["dish_name"].split(" (")[0], d["price"]) for d in broad["results"]]
    assert len(offers) == len(set(offers))
    assert ("Masala Dosa", 272) in offers and ("Mysore Masala Dosa", 272) in offers
    assert all("Dosa" in name for name, _ in offers)
    assert search("biryani") == {"results": [], "restaurant_dishes": {}}
    assert {d["restaurant_id"] for d in search("Dosa Co 25")["results"]} == {"R025"}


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
