"""
Basic API tests. Requires a running Postgres reachable via TEST_DATABASE_URL
(defaults to the same DB as DATABASE_URL against a `test_` schema in CI).
Run with: pytest
"""
import os

os.environ.setdefault("DATABASE_URL", "postgresql://itsupport:itsupport@localhost:5432/itsupport_simulator_test")

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_register_and_login_flow():
    email = "test_user_1@example.com"
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "username": "testuser1", "password": "supersecret123"},
    )
    assert res.status_code in (201, 400)  # 400 if already registered from a previous run

    res = client.post("/api/v1/auth/login", json={"email": email, "password": "supersecret123"})
    assert res.status_code == 200
    body = res.json()
    assert "access_token" in body
    assert "refresh_token" in body


def test_scenario_topics_endpoint():
    res = client.get("/api/v1/scenarios/topics")
    assert res.status_code == 200
    assert "Active Directory" in res.json()["topics"]


def test_unauthenticated_ticket_list_rejected():
    res = client.get("/api/v1/tickets/")
    assert res.status_code == 401
