def test_list_all_garments(client):
    data = client.get("/api/garments").json()
    assert len(data) == 4
    assert data[0]["image_url"] == "/media/garments/red-tee.jpg"


def test_filter_by_category(client):
    data = client.get("/api/garments", params={"category": "top"}).json()
    assert {g["slug"] for g in data} == {"red-tee", "navy-polo"}


def test_filters_combine(client):
    data = client.get("/api/garments", params={"category": "top", "max_price": 1000}).json()
    assert [g["slug"] for g in data] == ["red-tee"]


def test_price_range(client):
    data = client.get("/api/garments", params={"min_price": 1500, "max_price": 5000}).json()
    assert {g["slug"] for g in data} == {"pink-jeans", "green-gown"}


def test_filter_options(client):
    data = client.get("/api/garments/filters").json()
    assert data["categories"] == ["bottom", "dress", "top"]
    assert data["min_price"] == 799 and data["max_price"] == 4999


def test_get_one_and_404(client):
    first = client.get("/api/garments").json()[0]
    assert client.get(f"/api/garments/{first['id']}").json()["slug"] == first["slug"]
    assert client.get("/api/garments/9999").status_code == 404


def test_list_models_by_gender(client):
    data = client.get("/api/models", params={"gender": "men"}).json()
    assert [m["name"] for m in data] == ["Theo"]
