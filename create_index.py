from azure.identity import DefaultAzureCredential

from azure.search.documents.indexes import SearchIndexClient

from azure.search.documents.indexes.models import (
    SearchIndex,
    SimpleField,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    VectorSearch,
    HnswAlgorithmConfiguration,
    HnswParameters,
    VectorSearchProfile,
)

SEARCH_ENDPOINT = (
    "https://grainspec-search-service.search.windows.net"
)

INDEX_NAME = "supplier-documents"
VECTOR_DIMENSIONS = 1536

credential = DefaultAzureCredential()

index_client = SearchIndexClient(
    endpoint=SEARCH_ENDPOINT,
    credential=credential
)

fields = [
    SimpleField(
        name="id",
        type=SearchFieldDataType.String,
        key=True
    ),
    SimpleField(
        name="document_id",
        type=SearchFieldDataType.String,
        filterable=True
    ),
    SimpleField(
        name="supplier_id",
        type=SearchFieldDataType.String,
        filterable=True,
        facetable=True
    ),
    SimpleField(
        name="tenant_id",
        type=SearchFieldDataType.String,
        filterable=True
    ),
    SearchableField(
        name="title",
        type=SearchFieldDataType.String
    ),
    SearchableField(
        name="content",
        type=SearchFieldDataType.String
    ),
    SimpleField(
        name="source",
        type=SearchFieldDataType.String
    ),
    SimpleField(
        name="chunk_number",
        type=SearchFieldDataType.Int32,
        filterable=True,
        sortable=True
    ),
    SearchField(
        name="content_vector",
        type=SearchFieldDataType.Collection(
            SearchFieldDataType.Single
        ),
        searchable=True,
        hidden=True,
        vector_search_dimensions=VECTOR_DIMENSIONS,
        vector_search_profile_name="grainspec-vector-profile"
    )
]

vector_search = VectorSearch(
    algorithms=[
        HnswAlgorithmConfiguration(
            name="grainspec-hnsw",
            parameters=HnswParameters(
                m=4,
                ef_construction=400,
                ef_search=500,
                metric="cosine"
            )
        )
    ],
    profiles=[
        VectorSearchProfile(
            name="grainspec-vector-profile",
            algorithm_configuration_name="grainspec-hnsw"
        )
    ]
)

index = SearchIndex(
    name=INDEX_NAME,
    fields=fields,
    vector_search=vector_search
)

result = index_client.create_or_update_index(index)

print("Index created or updated:", result.name)

print("\nIndex fields:")

for field in result.fields:
    print(f"  {field.name}: {field.type}")

print("\nAvailable indexes:")

for name in index_client.list_index_names():
    print(f"  {name}")