from unittest.mock import patch

import httpx
import openai

from fastapi.testclient import TestClient

from app import app
from errors import TenantIsolationError
import pytest
from authorization import authorize_tenant

@pytest.fixture(autouse=True)
def mock_authorization():
    app.dependency_overrides[authorize_tenant] = (
        lambda: "TENANT-001"
    )

    yield

    app.dependency_overrides.pop(
        authorize_tenant, None
    )

    
client = TestClient(app)


def test_invalid_request():

    response = client.post(
        "/ask",
        json={"question": ""}
    )

    assert response.status_code == 422


def test_tenant_isolation_failure():

    with patch(
        "app.ask",
        side_effect=TenantIsolationError()
    ):

        response = client.post(
            "/ask",
            json={"question": "Test question"}
        )

    assert response.status_code == 500

    error = response.json()["error"]

    assert error["code"] == "TENANT_ISOLATION_VIOLATION"
    assert error["retryable"] is False


def test_model_rate_limit():

    upstream_response = httpx.Response(
        status_code=429,
        request=httpx.Request(
            "POST",
            "https://example.com"
        )
    )

    exception = openai.RateLimitError(
        "Rate limit exceeded",
        response=upstream_response,
        body=None
    )

    with patch("app.ask", side_effect=exception):

        response = client.post(
            "/ask",
            json={"question": "Test question"}
        )

    assert response.status_code == 503

    error = response.json()["error"]

    assert error["code"] == "DEPENDENCY_RATE_LIMITED"
    assert error["retryable"] is True


def test_unexpected_error():

    with patch(
        "app.ask",
        side_effect=RuntimeError("Sensitive internal detail")
    ):

        response = client.post(
            "/ask",
            json={"question": "Test question"}
        )

    assert response.status_code == 500
    assert "Sensitive internal detail" not in response.text
    assert "X-Request-ID" in response.headers 

