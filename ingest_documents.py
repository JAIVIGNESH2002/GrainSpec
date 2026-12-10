import time
from openai import OpenAI

from azure.identity import (
    DefaultAzureCredential,
    get_bearer_token_provider
)

from azure.search.documents import SearchClient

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

documents = [
    {
        "id": "chunk-001",
        "document_id": "DOC-001",
        "supplier_id": "SUP-001",
        "tenant_id": "TENANT-001",
        "title": "Whey Protein Allergen Declaration",
        "content": (
            "Whey protein concentrate contains milk and soy. "
            "The product is manufactured in a facility "
            "that also processes peanuts."
        ),
        "source": "whey-allergens.pdf",
        "chunk_number": 1
    },
    {
        "id": "chunk-002",
        "document_id": "DOC-002",
        "supplier_id": "SUP-001",
        "tenant_id": "TENANT-001",
        "title": "Whey Protein Storage Requirements",
        "content": (
            "Store whey protein below 25 degrees Celsius "
            "in a cool, dry environment. "
            "Shelf life is 18 months from manufacture."
        ),
        "source": "whey-storage.pdf",
        "chunk_number": 1
    },
    {
        "id": "chunk-003",
        "document_id": "DOC-003",
        "supplier_id": "SUP-002",
        "tenant_id": "TENANT-001",
        "title": "Food Safety Certification",
        "content": (
            "The supplier holds an FSSC 22000 certificate "
            "valid until March 31, 2027. "
            "Annual surveillance audits are required."
        ),
        "source": "food-safety.pdf",
        "chunk_number": 1
    },
    {
        "id": "chunk-004",
        "document_id": "DOC-004",
        "supplier_id": "SUP-002",
        "tenant_id": "TENANT-001",
        "title": "Manufacturing Facility",
        "content": (
            "The supplier operates a manufacturing "
            "facility in Hamburg, Germany. "
            "The facility produces food-grade ingredients."
        ),
        "source": "facility-details.pdf",
        "chunk_number": 1
    },
    {
        "id": "chunk-005",
        "document_id": "DOC-005",
        "supplier_id": "SUP-003",
        "tenant_id": "TENANT-002",
        "title": "Whey Protein Allergen Declaration",
        "content": (
            "Whey protein isolate contains milk. "
            "The product does not contain soy and is "
            "manufactured in a peanut-free facility."
        ),
        "source": "isolate-allergens.pdf",
        "chunk_number": 1
    },
    {
        "id": "chunk-006",
        "document_id": "DOC-006",
        "supplier_id": "SUP-003",
        "tenant_id": "TENANT-002",
        "title": "Whey Protein Storage Requirements",
        "content": (
            "Store whey protein isolate below "
            "20 degrees Celsius. "
            "Shelf life is 24 months from manufacture."
        ),
        "source": "isolate-storage.pdf",
        "chunk_number": 1
    }
]

# Generate embeddings in a single batch
start = time.perf_counter()

response = embedding_client.embeddings.create(
    model="grainspec-embedding",
    input=[doc["content"] for doc in documents]
)

embedding_latency = time.perf_counter() - start

# Associate embeddings with their source documents
for item in response.data:
    vector = item.embedding

    if len(vector) != 1536:
        raise ValueError("Unexpected embedding dimensions")

    documents[item.index]["content_vector"] = vector

print("Embeddings generated:", len(response.data))
print("Embedding tokens:", response.usage.total_tokens)
print(f"Embedding latency: {embedding_latency:.2f}s")

# Upload documents to Azure AI Search
start = time.perf_counter()

results = search_client.upload_documents(
    documents=documents
)

upload_latency = time.perf_counter() - start

# Validate individual indexing results
success_count = 0

for result in results:
    if result.succeeded:
        success_count += 1
        print(f"SUCCESS: {result.key}")
    else:
        print(f"FAILED: {result.key}")
        print(result.error_message)

print(f"\nIndexed: {success_count}/{len(documents)}")
print(f"Upload latency: {upload_latency:.2f}s")

if success_count != len(documents):
    raise RuntimeError("Document ingestion partially failed")