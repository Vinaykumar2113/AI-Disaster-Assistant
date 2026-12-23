import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["OPENAI_API_KEY"] = ""
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["ADMIN_PASSWORD"] = "correct-horse"

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app import ratelimit
from app.main import app


def headers(response):
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    ratelimit._failures.clear()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def admin(client):
    return headers(client.post("/api/login", data={"username": "admin@example.com", "password": "correct-horse"}))


@pytest.fixture
def citizen(client):
    def make(name):
        body = {"full_name": name, "email": f"{name}@example.com", "password": "correct-horse"}
        return headers(client.post("/api/register", json=body))

    return make


@pytest.fixture
def officer(client, admin, citizen):
    def make(name):
        login = citizen(name)
        user_id = client.get("/api/profile", headers=login).json()["id"]
        assert client.put(f"/api/users/{user_id}", headers=admin, json={"role": "officer"}).status_code == 200
        return login

    return make
