
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.database import get_db
from app.auth.dependencies import get_current_active_user


@pytest.fixture
def client(db_session):
    """Create a TestClient using the test database."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_current_active_user, None)


@pytest.fixture
def registration_data(fake_user_data):
    """Generate valid registration information."""
    return {
        **fake_user_data,
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }


# Application and Web Page Tests

def test_homepage(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_login_page(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_register_page(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_dashboard_page(client):
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# Registration Tests

def test_register_success(client, registration_data):
    response = client.post(
        "/auth/register",
        json=registration_data
    )

    assert response.status_code == 201

    result = response.json()

    assert result["username"] == registration_data["username"]
    assert result["email"] == registration_data["email"]


def test_register_duplicate_user(client, registration_data):
    first_response = client.post(
        "/auth/register",
        json=registration_data
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/auth/register",
        json=registration_data
    )

    assert second_response.status_code == 400


def test_register_invalid_password(client, registration_data):
    registration_data["password"] = "short"
    registration_data["confirm_password"] = "short"

    response = client.post(
        "/auth/register",
        json=registration_data
    )

    assert response.status_code == 422


# JSON Login Tests

def test_login_success(client, registration_data):
    registration = client.post(
        "/auth/register",
        json=registration_data
    )

    assert registration.status_code == 201

    response = client.post(
        "/auth/login",
        json={
            "username": registration_data["username"],
            "password": registration_data["password"]
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["access_token"]
    assert result["refresh_token"]
    assert result["token_type"] == "bearer"


def test_login_invalid_credentials(client, registration_data):
    response = client.post(
        "/auth/login",
        json={
            "username": registration_data["username"],
            "password": "WrongPassword123!"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_form_success(client, registration_data):
    registration = client.post(
        "/auth/register",
        json=registration_data
    )

    assert registration.status_code == 201

    response = client.post(
        "/auth/token",
        data={
            "username": registration_data["username"],
            "password": registration_data["password"]
        }
    )

    assert response.status_code == 200

    result = response.json()

    assert result["access_token"]
    assert result["token_type"] == "bearer"


def test_login_form_invalid_credentials(client):
    response = client.post(
        "/auth/token",
        data={
            "username": "nonexistent_user",
            "password": "WrongPassword123!"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


# Calculation Authorization Tests
def test_calculations_require_authentication(client):
    response = client.get("/calculations")

    assert response.status_code == 401


# Calculation CRUD Tests
def test_calculation_crud(client, test_user):
    """Test creating, listing, retrieving, updating and deleting."""

    # Override authentication for this test user.
    app.dependency_overrides[get_current_active_user] = (
        lambda: test_user
    )

    # Create a calculation
    create_response = client.post(
        "/calculations",
        json={
            "type": "addition",
            "inputs": [10, 5, 3]
        }
    )

    assert create_response.status_code == 201

    calculation = create_response.json()
    calculation_id = calculation["id"]

    assert calculation["result"] == 18.0

    # List calculations
    list_response = client.get("/calculations")

    assert list_response.status_code == 200
    assert len(list_response.json()) >= 1

    # Retrieve a calculation
    get_response = client.get(
        f"/calculations/{calculation_id}"
    )

    assert get_response.status_code == 200
    assert get_response.json()["id"] == calculation_id

    # Update the calculation
    update_response = client.put(
        f"/calculations/{calculation_id}",
        json={"inputs": [20, 10]}
    )

    assert update_response.status_code == 200
    assert update_response.json()["result"] == 30.0

    # Delete the calculation
    delete_response = client.delete(
        f"/calculations/{calculation_id}"
    )

    assert delete_response.status_code == 204

    # Verify that the calculation was deleted
    missing_response = client.get(
        f"/calculations/{calculation_id}"
    )

    assert missing_response.status_code == 404


def test_calculation_invalid_id(client, test_user):
    app.dependency_overrides[get_current_active_user] = (
        lambda: test_user
    )

    response = client.get("/calculations/not-a-valid-uuid")

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid calculation id format."


def test_calculation_not_found(client, test_user):
    app.dependency_overrides[get_current_active_user] = (
        lambda: test_user
    )

    from uuid import uuid4

    response = client.get(
        f"/calculations/{uuid4()}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Calculation not found."