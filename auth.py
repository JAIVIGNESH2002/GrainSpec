import jwt

from jwt import PyJWKClient
from jwt.exceptions import (
    InvalidTokenError,
    PyJWKClientError,
    PyJWKClientConnectionError
)

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

import config


bearer_scheme = HTTPBearer(auto_error=False)

jwks_client = PyJWKClient(
    config.JWKS_URL,
    cache_jwk_set=True,
    lifespan=300,
    timeout=5
)


def unauthorized():
    return HTTPException(
        status_code=401,
        detail="Invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"}
    )


def authenticate(
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    )
):
    if credentials is None:
        raise unauthorized()

    token = credentials.credentials

    try:
        signing_key = (
            jwks_client.get_signing_key_from_jwt(token)
        )

        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=config.API_CLIENT_ID,
            issuer=config.TOKEN_ISSUER,
            options={
                "require": [
                    "exp",
                    "nbf",
                    "iss",
                    "aud",
                    "tid",
                    "oid",
                    "ver"
                ]
            }
        )

    except PyJWKClientConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Identity provider temporarily unavailable"
        )

    except (InvalidTokenError, PyJWKClientError):
        raise unauthorized()

    if claims["tid"] != config.ENTRA_TENANT_ID:
        raise unauthorized()

    if claims["ver"] != "2.0":
        raise unauthorized()

    scopes = claims.get("scp", "").split()

    if config.REQUIRED_SCOPE not in scopes:
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions"
        )

    return {
        "directory_id": claims["tid"],
        "user_id": claims["oid"],
        "client_id": claims.get("azp"),
        "scopes": scopes
    }