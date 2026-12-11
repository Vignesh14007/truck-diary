import os

# Set before importing the app so the real .env (Neon DB) is never used in tests.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_SECRET"] = "test-secret-for-pytest-only-0123456789"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402
from sqlmodel import Session, SQLModel, create_engine  # noqa: E402

from backend import models  # noqa: E402,F401
from backend.db import get_session  # noqa: E402
from backend.main import app  # noqa: E402


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)

    def override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    yield TestClient(app)
    app.dependency_overrides.clear()
    SQLModel.metadata.drop_all(engine)


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def signup(client, phone="9000000001", pin="1234", company="Raja Transports", name="Raja"):
    r = client.post(
        "/auth/signup-owner",
        json={"name": name, "phone": phone, "pin": pin, "company_name": company},
    )
    assert r.status_code == 201, r.text
    return r.json()["token"]


def login(client, phone, pin):
    return client.post("/auth/login", json={"phone": phone, "pin": pin})


def add_driver(client, owner_token, phone="9000000002", pin="5678", name="Kumar"):
    r = client.post(
        "/drivers", json={"name": name, "phone": phone, "pin": pin}, headers=auth(owner_token)
    )
    assert r.status_code == 201, r.text
    return r.json()


def add_truck(client, owner_token, number="TN01AB1234", driver_id=None):
    r = client.post(
        "/trucks", json={"number": number, "driver_id": driver_id}, headers=auth(owner_token)
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_signup_returns_token_and_me(client):
    token = signup(client)
    r = client.get("/me", headers=auth(token))
    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "owner"
    assert body["company_name"] == "Raja Transports"


def test_signup_rejects_bad_pin_and_duplicate_phone(client):
    for bad in ["123", "12345", "12a4", ""]:
        r = client.post(
            "/auth/signup-owner",
            json={"name": "A", "phone": "9111111111", "pin": bad, "company_name": "C"},
        )
        assert r.status_code == 422, bad
    signup(client, phone="9111111111")
    r = client.post(
        "/auth/signup-owner",
        json={"name": "B", "phone": "9111111111", "pin": "1111", "company_name": "D"},
    )
    assert r.status_code == 409


def test_login_returns_token_and_role(client):
    signup(client, phone="9000000001", pin="1234")
    r = login(client, "9000000001", "1234")
    assert r.status_code == 200
    assert r.json()["role"] == "owner"
    assert r.json()["token"]


def test_wrong_pin_rejected(client):
    signup(client, phone="9000000001", pin="1234")
    assert login(client, "9000000001", "9999").status_code == 401
    assert login(client, "9999999999", "1234").status_code == 401


def test_no_token_or_bad_token_is_401(client):
    assert client.get("/me").status_code == 401
    assert client.get("/me", headers=auth("not-a-jwt")).status_code == 401


def test_owner_adds_driver_and_truck(client):
    owner = signup(client)
    driver = add_driver(client, owner)
    truck = add_truck(client, owner, driver_id=driver["id"])
    assert truck["driver_name"] == "Kumar"

    drivers = client.get("/drivers", headers=auth(owner)).json()
    assert [d["name"] for d in drivers] == ["Kumar"]

    trucks = client.get("/trucks", headers=auth(owner)).json()
    assert trucks == [
        {"id": truck["id"], "number": "TN01AB1234", "driver_id": driver["id"], "driver_name": "Kumar"}
    ]


def test_one_driver_only_one_truck(client):
    owner = signup(client)
    driver = add_driver(client, owner)
    add_truck(client, owner, "TN01AA0001", driver["id"])
    r = client.post(
        "/trucks", json={"number": "TN01AA0002", "driver_id": driver["id"]}, headers=auth(owner)
    )
    assert r.status_code == 409


def test_patch_truck_assigns_and_unassigns_driver(client):
    owner = signup(client)
    driver = add_driver(client, owner)
    truck = add_truck(client, owner)
    r = client.patch(f"/trucks/{truck['id']}", json={"driver_id": driver["id"]}, headers=auth(owner))
    assert r.status_code == 200
    assert r.json()["driver_name"] == "Kumar"
    r = client.patch(f"/trucks/{truck['id']}", json={"driver_id": None}, headers=auth(owner))
    assert r.status_code == 200
    assert r.json()["driver_id"] is None


def test_driver_sees_only_their_own_truck(client):
    owner = signup(client)
    d1 = add_driver(client, owner, phone="9000000002", pin="1111", name="Kumar")
    d2 = add_driver(client, owner, phone="9000000003", pin="2222", name="Selvam")
    add_truck(client, owner, "TN01AA0001", d1["id"])
    add_truck(client, owner, "TN01AA0002", d2["id"])
    add_driver(client, owner, phone="9000000004", pin="3333", name="Murugan")

    t1 = login(client, "9000000002", "1111").json()
    assert t1["role"] == "driver"
    r = client.get("/my-truck", headers=auth(t1["token"]))
    assert r.status_code == 200
    assert r.json()["number"] == "TN01AA0001"

    t2 = login(client, "9000000003", "2222").json()["token"]
    assert client.get("/my-truck", headers=auth(t2)).json()["number"] == "TN01AA0002"

    t3 = login(client, "9000000004", "3333").json()["token"]
    r = client.get("/my-truck", headers=auth(t3))
    assert r.status_code == 200
    assert r.json() is None


def test_driver_calling_owner_routes_gets_403(client):
    owner = signup(client)
    add_driver(client, owner)
    truck = add_truck(client, owner)
    driver = login(client, "9000000002", "5678").json()["token"]
    h = auth(driver)
    assert client.get("/drivers", headers=h).status_code == 403
    assert client.post("/drivers", json={"name": "X", "phone": "9", "pin": "1234"}, headers=h).status_code == 403
    assert client.get("/trucks", headers=h).status_code == 403
    assert client.post("/trucks", json={"number": "X1"}, headers=h).status_code == 403
    assert client.patch(f"/trucks/{truck['id']}", json={"driver_id": None}, headers=h).status_code == 403


def test_owner_calling_driver_route_gets_403(client):
    owner = signup(client)
    assert client.get("/my-truck", headers=auth(owner)).status_code == 403


def test_owner_cannot_see_other_company_data(client):
    owner_a = signup(client, phone="9000000001", company="A Transports")
    owner_b = signup(client, phone="9000000009", company="B Transports")
    driver_b = add_driver(client, owner_b, phone="9000000010", name="B Driver")
    truck_b = add_truck(client, owner_b, "TN09BB9999", driver_b["id"])
    driver_a = add_driver(client, owner_a, phone="9000000011", name="A Driver")

    # Lists only show own company
    assert client.get("/trucks", headers=auth(owner_a)).json() == []
    assert [d["name"] for d in client.get("/drivers", headers=auth(owner_a)).json()] == ["A Driver"]

    # Another company's truck is 404
    r = client.patch(f"/trucks/{truck_b['id']}", json={"driver_id": None}, headers=auth(owner_a))
    assert r.status_code == 404

    # Another company's driver cannot be assigned
    r = client.post("/trucks", json={"number": "TN01X1", "driver_id": driver_b["id"]}, headers=auth(owner_a))
    assert r.status_code == 404

    # company_id in the body is ignored: truck lands in owner A's company
    r = client.post(
        "/trucks", json={"number": "TN01A0001", "company_id": 999, "driver_id": driver_a["id"]},
        headers=auth(owner_a),
    )
    assert r.status_code == 201
    assert [t["number"] for t in client.get("/trucks", headers=auth(owner_b)).json()] == ["TN09BB9999"]
