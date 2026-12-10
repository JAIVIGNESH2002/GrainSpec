from openai import OpenAI
from azure.identity import (
    DefaultAzureCredential,
    get_bearer_token_provider
)
import time

# Authentication
credential = DefaultAzureCredential()

token_provider = get_bearer_token_provider(
    credential,
    "https://cognitiveservices.azure.com/.default"
)

# Initialize client
client = OpenAI(
    base_url="https://ai-grainspec-dev.services.ai.azure.com/openai/v1/",
    api_key=token_provider,
    timeout=30.0,
    max_retries=0
)

# Measure inference latency
start = time.perf_counter()

response = client.responses.create(
    model="grainspec-llm",
    input="Explain what an allergen declaration is in two sentences.",
    max_output_tokens=200
)

latency = time.perf_counter() - start

# Inspect response
print("Response:", response.output_text)
print("Response ID:", response.id)
print("Model:", response.model)
print("Status:", response.status)
print("Input tokens:", response.usage.input_tokens)
print("Output tokens:", response.usage.output_tokens)
print("Total tokens:", response.usage.total_tokens)
print(f"Latency: {latency:.2f} seconds")