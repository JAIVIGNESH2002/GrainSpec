import time
from types import SimpleNamespace
from unittest.mock import patch

import jwt
import pytest

from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app import app
import config


client = TestClient(app)

TEST_USER_ID = "11111111-1111-4111-8111-111111111111"


@pytest.fixture(scope="module")
def private_key():
    return rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )


@pytest.fixture(autouse=True)
def mock_jwks(private_key):
    with patch(
        "auth.jwks_client.get_signing_key_from_jwt",
        return_value=SimpleNamespace(
            key=private_key.public_key()
        )
    ):
        yield


@pytest.fixture
def make_token(private_key):
    def generate(**overrides):
        now = int(time.time())

        claims = {
            "iss": config.TOKEN_ISSUER,
            "aud": config.API_CLIENT_ID,
            "tid": config.ENTRA_TENANT_ID,
            "oid": TEST_USER_ID,
            "ver": "2.0",
            "scp": "access_as_user",
            "iat": now,
            "nbf": now,
            "exp": now + 3600
        }

        claims.update(overrides)

        return jwt.encode(
            claims,
            private_key,
            algorithm="RS256",
            headers={"kid": "test-key"}
        )

    return generate


def auth_headers(token):
    return {
        "Authorization": f"Bearer {token}"
    }

def test_missing_token():
    response = client.get("/whoami")

    assert response.status_code == 401


def test_valid_token(make_token):
    response = client.get(
        "/whoami",
        headers=auth_headers(make_token())
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == TEST_USER_ID


def test_wrong_audience(make_token):
    token = make_token(aud="another-application")

    response = client.get(
        "/whoami",
        headers=auth_headers(token)
    )

    assert response.status_code == 401


def test_wrong_issuer(make_token):
    token = make_token(iss="https://untrusted.example")

    response = client.get(
        "/whoami",
        headers=auth_headers(token)
    )

    assert response.status_code == 401


def test_expired_token(make_token):
    token = make_token(
        exp=int(time.time()) - 60
    )

    response = client.get(
        "/whoami",
        headers=auth_headers(token)
    )

    assert response.status_code == 401


def test_missing_scope(make_token):
    token = make_token(scp="unrelated_permission")

    response = client.get(
        "/whoami",
        headers=auth_headers(token)
    )

    assert response.status_code == 403


def test_wrong_directory(make_token):
    token = make_token(tid="untrusted-directory")

    response = client.get(
        "/whoami",
        headers=auth_headers(token)
    )

    assert response.status_code == 401

def test_invalid_signature(make_token):
    valid_token = make_token()

    claims = jwt.decode(
        valid_token,
        options={"verify_signature": False}
    )

    attacker_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )

    forged_token = jwt.encode(
        claims,
        attacker_key,
        algorithm="RS256",
        headers={"kid": "test-key"}
    )

    response = client.get(
        "/whoami",
        headers=auth_headers(forged_token)
    )

    assert response.status_code == 401

def test_no_tenant_membership(make_token):
    with patch("config.TENANT_MEMBERSHIPS", {}):
        with patch("app.ask") as mock_ask:
            response = client.post(
                "/ask",
                headers=auth_headers(make_token()),
                json={"question": "What is the shelf life?"}
            )

            assert response.status_code == 403
            mock_ask.assert_not_called()


@pytest.mark.parametrize(
    "tenant_id",
    ["TENANT-001", "TENANT-002"]
)
def test_authorized_tenant(make_token, tenant_id):
    memberships = {
        f"{config.ENTRA_TENANT_ID}:{TEST_USER_ID}": tenant_id
    }

    with patch("config.TENANT_MEMBERSHIPS", memberships):
        with patch(
            "app.ask",
            return_value={"answer": "Test answer"}
        ) as mock_ask:

            response = client.post(
                "/ask",
                headers=auth_headers(make_token()),
                json={
                    "question": "What is the shelf life?"
                }
            )

            assert response.status_code == 200

            mock_ask.assert_called_once_with(
                question="What is the shelf life?",
                tenant_id=tenant_id
            )