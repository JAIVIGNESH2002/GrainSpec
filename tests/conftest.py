import os

TEST_ENV = {
    "AI_ENDPOINT": "https://example.invalid/openai/v1/",
    "LLM_MODEL": "test-llm",
    "EMBEDDING_MODEL": "test-embedding",
    "SEARCH_ENDPOINT": "https://example.invalid",
    "SEARCH_INDEX": "supplier-documents",
    "RETRIEVAL_TOP_K": "3",
    "MAX_OUTPUT_TOKENS": "300",
    "ENTRA_TENANT_ID": "00000000-0000-4000-8000-000000000001",
    "API_CLIENT_ID": "00000000-0000-4000-8000-000000000002",
    "TENANT_MEMBERSHIPS": "{}"
}

for key, value in TEST_ENV.items():
    os.environ[key] = value

os.environ.pop(
    "APPLICATIONINSIGHTS_CONNECTION_STRING",
    None
)