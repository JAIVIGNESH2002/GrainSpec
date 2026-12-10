from openai import OpenAI
from azure.identity import (
    DefaultAzureCredential,
    get_bearer_token_provider
)
import numpy as np
import time

credential = DefaultAzureCredential()

token_provider = get_bearer_token_provider(
    credential,
    "https://cognitiveservices.azure.com/.default"
)

client = OpenAI(
    base_url="https://ai-grainspec-dev.services.ai.azure.com/openai/v1/",
    api_key=token_provider,
    timeout=30.0,
    max_retries=0
)

texts = [
    "Whey protein contains milk and soy allergens.",
    "This ingredient is not suitable for people with dairy allergies.",
    "The supplier's food safety certificate expires in March 2027.",
    "The supplier operates a manufacturing facility in Germany."
]

start = time.perf_counter()

response = client.embeddings.create(
    model="grainspec-embedding",
    input=texts
)

latency = time.perf_counter() - start

vectors = np.array([
    item.embedding for item in response.data
])

print("Number of vectors:", len(vectors))
print("Vector dimensions:", vectors.shape[1])
print("First 10 values:", vectors[0][:10])
print("Token usage:", response.usage.total_tokens)
print(f"Latency: {latency:.2f} seconds")

# Calculate cosine similarity
def cosine_similarity(a, b):
    return np.dot(a, b) / (
        np.linalg.norm(a) * np.linalg.norm(b)
    )

print("\nSimilarity against the first document:")

for i in range(1, len(texts)):
    score = cosine_similarity(vectors[0], vectors[i])

    print(f"\nDocument: {texts[i]}")
    print(f"Similarity: {score:.4f}")