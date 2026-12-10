import os
import json

def required_env(name):
    value = os.getenv(name)

    if not value:
        raise RuntimeError(
            f"Missing environment variable: {name}"
        )

    return value


AI_ENDPOINT = required_env("AI_ENDPOINT")
SEARCH_ENDPOINT = required_env("SEARCH_ENDPOINT")
SEARCH_INDEX = required_env("SEARCH_INDEX")

EMBEDDING_MODEL = required_env("EMBEDDING_MODEL")
LLM_MODEL = required_env("LLM_MODEL")

PROMPT_VERSION = "1.0.0"

TENANT_MEMBERSHIPS = json.loads(
    required_env("TENANT_MEMBERSHIPS")
)

if not isinstance(TENANT_MEMBERSHIPS, dict):
    raise ValueError(
        "TENANT_MEMBERSHIPS must be a JSON object"
    )

for identity, tenant in TENANT_MEMBERSHIPS.items():
    if not isinstance(tenant, str) or not tenant.strip():
        raise ValueError(
            "Invalid tenant membership configuration"
        )

RETRIEVAL_TOP_K = int(
    os.getenv("RETRIEVAL_TOP_K", "3")
)

MAX_OUTPUT_TOKENS = int(
    os.getenv("MAX_OUTPUT_TOKENS", "300")
)

if RETRIEVAL_TOP_K < 1:
    raise ValueError("RETRIEVAL_TOP_K must be positive")

if MAX_OUTPUT_TOKENS < 1:
    raise ValueError("MAX_OUTPUT_TOKENS must be positive")

ENTRA_TENANT_ID = required_env("ENTRA_TENANT_ID")
API_CLIENT_ID = required_env("API_CLIENT_ID")

TOKEN_ISSUER = (
    f"https://login.microsoftonline.com/"
    f"{ENTRA_TENANT_ID}/v2.0"
)

JWKS_URL = (
    f"https://login.microsoftonline.com/"
    f"{ENTRA_TENANT_ID}/discovery/v2.0/keys"
)

REQUIRED_SCOPE = "access_as_user"