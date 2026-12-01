import pytest
from fastapi.testclient import TestClient

from src import app as app_module


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(
        app_module,
        "activities",
        {
            "Test Activity": {
                "description": "A test activity",
                "schedule": "Mondays",
                "max_participants": 2,
                "participants": ["existing@example.com"],
            }
        },
    )

    with TestClient(app_module.app) as test_client:
        yield test_client


def test_get_activities_returns_activity_data(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json()["Test Activity"]["participants"] == ["existing@example.com"]


def test_signup_adds_participant(client):
    response = client.post(
        "/activities/Test Activity/signup",
        params={"email": "new@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {"message": "Signed up new@example.com for Test Activity"}
    assert client.get("/activities").json()["Test Activity"]["participants"] == [
        "existing@example.com",
        "new@example.com",
    ]


def test_signup_rejects_duplicate_participant(client):
    response = client.post(
        "/activities/Test Activity/signup",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up for this activity"
    assert client.get("/activities").json()["Test Activity"]["participants"] == [
        "existing@example.com"
    ]


def test_signup_returns_not_found_for_unknown_activity(client):
    response = client.post(
        "/activities/Unknown/signup",
        params={"email": "new@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant(client):
    response = client.delete(
        "/activities/Test Activity/signup",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered existing@example.com from Test Activity"
    }
    assert client.get("/activities").json()["Test Activity"]["participants"] == []


def test_unregister_returns_not_found_for_unknown_activity(client):
    response = client.delete(
        "/activities/Unknown/signup",
        params={"email": "existing@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_returns_not_found_for_unknown_participant(client):
    response = client.delete(
        "/activities/Test Activity/signup",
        params={"email": "missing@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_participant_can_sign_up_again_after_unregistering(client):
    email = "existing@example.com"
    client.delete("/activities/Test Activity/signup", params={"email": email})

    response = client.post(
        "/activities/Test Activity/signup",
        params={"email": email},
    )

    assert response.status_code == 200
    assert client.get("/activities").json()["Test Activity"]["participants"] == [email]
