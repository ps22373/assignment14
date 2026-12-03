
"""
Browser-based end-to-end tests for Calculation BREAD operations.

These tests use the existing Playwright page and fastapi_server fixtures
from tests/conftest.py.
"""

from uuid import uuid4

import pytest
from playwright.sync_api import expect

from app.models.user import User


PASSWORD = "SecurePass123!"


def make_user_data():
    """Return unique registration data for a browser test."""
    unique_id = uuid4().hex[:10]

    return {
        "first_name": "Calculation",
        "last_name": "Tester",
        "email": f"calc_{unique_id}@example.com",
        "username": f"calc_{unique_id}",
        "password": PASSWORD,
    }


def create_database_user(db_session):
    """Create a test user directly in the database."""
    user_data = make_user_data()

    user = User.register(db_session, user_data)

    db_session.commit()
    db_session.refresh(user)

    return user_data


def login_user(page, fastapi_server, db_session):
    """Log in through the browser and open the dashboard."""
    user_data = create_database_user(db_session)

    page.goto(f"{fastapi_server.rstrip('/')}/login")

    page.locator("#username").fill(user_data["username"])
    page.locator("#password").fill(user_data["password"])

    page.get_by_role("button", name="Sign in").click()

    page.wait_for_url("**/dashboard", timeout=7000)

    assert page.evaluate("localStorage.getItem('access_token')")

    return user_data


def create_calculation_through_ui(page):
    """Create an addition calculation through the dashboard."""
    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("10, 5")

    page.get_by_role("button", name="Calculate").click()

    success_alert = page.locator("#successAlert")
    success_alert.wait_for(state="visible")

    assert "Calculation complete" in success_alert.inner_text()

    calculation_row = page.locator("#calculationsTable tr").filter(
        has_text="10, 5"
    )

    expect(calculation_row).to_be_visible()

    return calculation_row


# Positive Scenarios

def test_create_calculation(page, fastapi_server, db_session):
    """An authenticated user can create a calculation."""
    login_user(page, fastapi_server, db_session)

    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("10, 5")

    page.get_by_role("button", name="Calculate").click()

    success_alert = page.locator("#successAlert")
    success_alert.wait_for(state="visible")

    assert "Calculation complete" in success_alert.inner_text()

    calculation_row = page.locator("#calculationsTable tr").filter(
        has_text="10, 5"
    )

    expect(calculation_row).to_be_visible()
    expect(calculation_row).to_contain_text("addition")
    expect(calculation_row).to_contain_text("15")


def test_retrieve_calculation(page, fastapi_server, db_session):
    """An authenticated user can retrieve a calculation."""
    login_user(page, fastapi_server, db_session)

    calculation_row = create_calculation_through_ui(page)

    calculation_row.get_by_role("link", name="View").click()

    page.wait_for_url("**/dashboard/view/**")

    calculation_card = page.locator("#calculationCard")
    expect(calculation_card).to_be_visible()

    calculation_details = page.locator("#calcDetails")

    expect(calculation_details).to_contain_text("addition")
    expect(calculation_details).to_contain_text("10")
    expect(calculation_details).to_contain_text("5")
    expect(calculation_details).to_contain_text("15")


def test_update_calculation(page, fastapi_server, db_session):
    """An authenticated user can update calculation inputs."""
    login_user(page, fastapi_server, db_session)

    calculation_row = create_calculation_through_ui(page)

    calculation_row.get_by_role("link", name="Edit").click()

    page.wait_for_url("**/dashboard/edit/**")

    expect(page.locator("#editCard")).to_be_visible()

    page.locator("#calcInputs").fill("20, 5")

    page.locator(
        '#editCalculationForm button[type="submit"]'
    ).click()

    # The application redirects to the calculation details page.
    page.wait_for_url("**/dashboard/view/**", timeout=7000)

    calculation_card = page.locator("#calculationCard")
    expect(calculation_card).to_be_visible()

    calculation_details = page.locator("#calcDetails")

    expect(calculation_details).to_contain_text("20")
    expect(calculation_details).to_contain_text("5")
    expect(calculation_details).to_contain_text("25")


def test_delete_calculation(page, fastapi_server, db_session):
    """An authenticated user can delete a calculation."""
    login_user(page, fastapi_server, db_session)

    calculation_row = create_calculation_through_ui(page)

    # Accept the browser confirmation dialog.
    page.once("dialog", lambda dialog: dialog.accept())

    calculation_row.locator(".delete-calc").click()

    success_alert = page.locator("#successAlert")
    success_alert.wait_for(state="visible")

    assert "Calculation deleted successfully" in (
        success_alert.inner_text()
    )

    # Verify that the calculation disappears from the dashboard.
    expect(
        page.locator("#calculationsTable tr").filter(has_text="10, 5")
    ).to_have_count(0, timeout=7000)


# Negative Scenarios

def test_calculation_rejects_invalid_inputs(
    page, fastapi_server, db_session
):
    """The dashboard rejects calculations with invalid inputs."""
    login_user(page, fastapi_server, db_session)

    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("invalid, 5")

    page.get_by_role("button", name="Calculate").click()

    error_alert = page.locator("#errorAlert")
    error_alert.wait_for(state="visible")

    assert "at least two valid numbers" in (
        error_alert.inner_text().lower()
    )

    # No calculation should be created.
    expect(
        page.locator("#calculationsTable tr").filter(has_text="invalid")
    ).to_have_count(0)


def test_calculations_reject_unauthorized_access(
    page, fastapi_server
):
    """Calculation endpoints reject requests without an access token."""
    response = page.request.get(
        f"{fastapi_server.rstrip('/')}/calculations"
    )

    assert response.status == 401


def test_calculation_error_responses(
    page, fastapi_server, db_session
):
    """Calculation endpoints return appropriate errors for invalid requests."""
    login_user(page, fastapi_server, db_session)

    base_url = fastapi_server.rstrip("/")

    token = page.evaluate("localStorage.getItem('access_token')")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    # Invalid calculation ID should return HTTP 400.
    invalid_id_response = page.request.get(
        f"{base_url}/calculations/not-a-valid-uuid",
        headers=headers
    )

    assert invalid_id_response.status == 400

    # A valid UUID that does not exist should return HTTP 404.
    missing_id = "00000000-0000-4000-8000-000000000000"

    missing_response = page.request.get(
        f"{base_url}/calculations/{missing_id}",
        headers=headers
    )

    assert missing_response.status == 404

    # An invalid calculation type should return HTTP 422.
    invalid_payload_response = page.request.post(
        f"{base_url}/calculations",
        headers=headers,
        data={
            "type": "invalid_operation",
            "inputs": [10, 5]
        }
    )

    assert invalid_payload_response.status == 422
