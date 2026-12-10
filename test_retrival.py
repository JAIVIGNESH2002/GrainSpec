import time

from openai import OpenAI
from azure.identity import (
    DefaultAzureCredential,
    get_bearer_token_provider
)

from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery

credential = DefaultAzureCredential()

token_provider = get_bearer_token_provider(
    credential,
    "https://cognitiveservices.azure.com/.default"
)

embedding_client = OpenAI(
    base_url="https://ai-grainspec-dev.services.ai.azure.com/openai/v1/",
    api_key=token_provider,
    timeout=30.0,
    max_retries=0
)

search_client = SearchClient(
    endpoint="https://grainspec-search-service.search.windows.net",
    index_name="supplier-documents",
    credential=credential
)

QUERY = "dairy allergy"

SELECT_FIELDS = [
    "id",
    "title",
    "content",
    "tenant_id",
    "source"
]


def display_results(label, **kwargs):

    start = time.perf_counter()

    results = list(
        search_client.search(
            select=SELECT_FIELDS,
            top=3,
            **kwargs
        )
    )

    latency = time.perf_counter() - start

    print(f"\n--- {label} ---")
    print(f"Latency: {latency:.2f}s")
    print(f"Results: {len(results)}")

    for result in results:
        print(f"\nID: {result['id']}")
        print(f"Title: {result['title']}")
        print(f"Tenant: {result['tenant_id']}")
        print(f"Score: {result['@search.score']:.4f}")
        print(f"Content: {result['content']}")


# Experiment 1: Keyword search
display_results(
    "KEYWORD SEARCH",
    search_text=QUERY
)


# Generate query embedding
start = time.perf_counter()

response = embedding_client.embeddings.create(
    model="grainspec-embedding",
    input=QUERY
)

query_vector = response.data[0].embedding

print("\nQuery embedding generated")
print("Embedding tokens:", response.usage.total_tokens)
print(f"Embedding latency: {time.perf_counter() - start:.2f}s")


vector_query = VectorizedQuery(
    vector=query_vector,
    k_nearest_neighbors=3,
    fields="content_vector"
)


# Experiment 2: Vector search
display_results(
    "VECTOR SEARCH",
    search_text=None,
    vector_queries=[vector_query]
)


# Experiment 3: Hybrid search
display_results(
    "HYBRID SEARCH",
    search_text=QUERY,
    vector_queries=[vector_query]
)


# Experiment 4: Tenant-filtered hybrid search
display_results(
    "TENANT-FILTERED HYBRID SEARCH",
    search_text=QUERY,
    vector_queries=[vector_query],
    # filter="tenant_id eq 'TENANT-001'",   
    vector_filter_mode="preFilter"
)