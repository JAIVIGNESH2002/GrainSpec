import os
import json

import msal
import jwt
import requests

TENANT_ID = os.environ["ENTRA_TENANT_ID"]
API_CLIENT_ID = os.environ["API_CLIENT_ID"]
CLIENT_APP_ID = os.environ["CLIENT_APP_ID"]
BASE_URL = os.getenv(
    "APP_URL",
    "http://127.0.0.1:8000"
).rstrip("/")
AUTHORITY = (
    f"https://login.microsoftonline.com/{TENANT_ID}"
)

SCOPES = [
    f"api://{API_CLIENT_ID}/access_as_user"
]

client = msal.PublicClientApplication(
    client_id=CLIENT_APP_ID,
    authority=AUTHORITY
)
print(BASE_URL)
result = client.acquire_token_interactive(
    scopes=SCOPES
)

if "access_token" not in result:
    raise RuntimeError(
        result.get(
            "error_description",
            "Authentication failed"
        )
    )

access_token = result["access_token"]

print("\nAuthentication successful")

header = jwt.get_unverified_header(access_token)

print("\nToken header:")
print(json.dumps(header, indent=2))

# Decode for inspection only.
# This does NOT validate the token.
claims = jwt.decode(
    access_token,
    options={"verify_signature": False}
)

selected_claims = {
    key: claims.get(key)
    for key in [
        "ver",
        "iss",
        "aud",
        "tid",
        "oid",
        "azp",
        "scp",
        "iat",
        "nbf",
        "exp"
    ]
}

print(json.dumps(selected_claims, indent=2))

response = requests.post(
    f"{BASE_URL}/ask",
    headers={
        "Authorization": f"Bearer {access_token}"
    },
    json={
        "question": "What is the shelf life of whey protein?"
    },
    timeout=60
)

print("\nRAG API status:", response.status_code)
print(json.dumps(response.json(), indent=2))