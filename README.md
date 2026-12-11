# GrainSpec

**Azure AI infrastructure and operations platform for supplier document intelligence**

GrainSpec is an independent engineering lab for deploying, securing, observing and releasing a retrieval-augmented generation (RAG) service on Azure. The workload answers questions about synthetic supplier specifications, certifications, allergens and storage requirements, citing the supporting document chunks or abstaining when evidence is insufficient.

The emphasis is on operating the AI workload, not building a full commercial compliance product.

## Architecture

```mermaid
flowchart TD
    U[Client / MSAL] -->|Entra access token| A[FastAPI on Azure Container Apps]
    E[Microsoft Entra ID] -->|JWT signing keys| A
    A --> B[JWT validation and tenant authorization]
    B --> R[RAG orchestration]
    R -->|Query embedding| F[Azure AI Foundry]
    R -->|Hybrid retrieval with tenant filter| S[Azure AI Search]
    R -->|Authorized context and question| F
    F -->|Grounded answer| R
    A -->|OpenTelemetry| M[Application Insights]
    M --> L[Log Analytics]
    I[Python ingestion script] -->|Batch embeddings| F
    I -->|Text, metadata and vectors| S
    G[GitHub Actions] -->|OIDC federation| D[Deployment identity]
    D -->|Live evaluation| F
    D -->|Read index| S
    G -->|Build and push| C[Azure Container Registry]
    C -->|Managed identity image pull| A
    D -->|Deploy candidate revision| A
```

### Runtime and retrieval

- Python/FastAPI API, packaged as a non-root Python 3.12 container.
- Azure AI Foundry generation and embedding deployments (GPT-4.1-mini and text-embedding-3-small during the lab).
- Azure AI Search with 1,536-dimensional vectors, HNSW, hybrid keyword/vector retrieval and tenant metadata filtering.
- External vectorization: the Python ingestion script batches embedding requests and checks individual indexing results.
- Azure Container Apps consumption profile, private registry, managed HTTPS ingress, versioned revisions.
- OpenTelemetry and Application Insights for correlated request and operation spans.

The indexed corpus contains six synthetic chunks across two application tenants. The same query about whey protein shelf life returns 18 months for one tenant and 24 months for the other. These are fictional examples, not food safety guidance.

## Security model

| Boundary | Control |
| --- | --- |
| Client to API | Single-directory Entra OAuth authorization code flow with PKCE; JWT signature, issuer, audience, validity and delegated scope checks |
| Customer access | Server-controlled identity-to-tenant mapping using directory and user object IDs |
| Retrieval | Tenant pre-filter plus defensive validation of returned document ownership; fail closed on violation |
| API to Azure | User-assigned managed identity and resource-scoped RBAC; read-only search access |
| Image delivery | ACR authentication using managed identity, without registry admin credentials |
| GitHub to Azure | Separate deployment identity with GitHub OIDC federation and resource-scoped RBAC |

Customer isolation is logical, within a shared index. The runtime identity can read the shared index, so application authorization is essential. Tenant metadata alone is not an authorization boundary. No actual customer data is used.

## AI delivery pipeline

```mermaid
flowchart LR
    A[Commit to main] --> B[Software and security tests]
    B --> C[Live RAG evaluations]
    C -->|Pass| D[Build and push image]
    C -->|Fail| X[Block release]
    D --> E[Candidate revision at 0 percent traffic]
    E --> F[Health and readiness smoke tests]
    F --> G[Manual promotion]
    G --> H[Canary / full traffic]
    H -->|Rollback| S[Previous stable revision]
```

Pull requests run software tests only. Trusted main-branch runs use federated Azure credentials for evaluation, image publishing and candidate deployment. The workflow records the evaluation report, commit, image digest and revision. Traffic is pinned to named revisions before deployment, and promotion remains manual.

### Validation evidence from the lab

| Check | Observed result |
| --- | --- |
| Software and security regression suite | 15/15 passed |
| Live RAG evaluation baseline | 6/6 passed |
| Tenant-filter regression | 0/6 passed; defensive validation rejected cross-tenant retrieval |
| Cloud CI/CD regression simulation | Evaluation failure blocked image publishing and candidate deployment; stable application remained available |
| Recovery | Regression reverted; restored workflow succeeded |
| Candidate validation | Seven manual smoke checks passed, including authenticated inference and correlated cloud telemetry |
| Release management | 90/10 canary, full promotion, rollback to previous revision and restoration validated |

The six-case evaluation baseline checks expected facts and citation IDs, abstention, tenant-dependent responses and one basic prompt injection scenario. It is intentionally small and rule-based, not a comprehensive assessment of correctness, groundedness or security.

## Observability

The API exports telemetry to Application Insights through Azure Monitor OpenTelemetry. A single request can be correlated with the following custom spans:

- `rag.embedding`: embedding latency and token usage.
- `rag.retrieval`: retrieval latency, strategy, top-k and result count.
- `rag.generation`: generation latency, input/output token usage, model and prompt version.

Custom counters track tokens and tenant-isolation violations; a histogram records successful operation durations. Raw questions, document text and access tokens are not deliberately added to custom telemetry attributes.

Example KQL for stage latency (Application Insights resource scope):

```kusto
dependencies
| where timestamp > ago(1h)
| where name in ("rag.embedding", "rag.retrieval", "rag.generation")
| summarize Calls=count(),
    P50=percentile(duration,50),
    P95=percentile(duration,95) by name
```

These are operational metrics from a small lab, not a production SLO or capacity benchmark.

## Repository guide

| Path | Purpose |
| --- | --- |
| `app.py` | FastAPI routes and request handling |
| `auth.py`, `authorization.py` | Token validation and tenant authorization |
| `rag_pipeline.py` | Embedding, hybrid retrieval and answer generation |
| `create_index.py`, `ingest_documents.py` | Index provisioning and synthetic data ingestion |
| `health.py`, `error_handler.py` | Health checks and dependency error classification |
| `telemetry.py` | Azure Monitor and custom OpenTelemetry instrumentation |
| `tests/` | Software and security regression tests |
| `evaluations/` | Live evaluation dataset and runner |
| `.github/workflows/` | Federation validation and evaluation-gated delivery |
| `Dockerfile` | Non-root container image |

## Run locally

Prerequisites: Python 3.12 recommended, Azure CLI, and access to the configured AI Foundry and AI Search resources. For authenticated API calls, configure the API and public client app registrations, delegated scope and server-side tenant membership. Use only synthetic data.

```bash
python -m venv .venv
source .venv/bin/activate  # Git Bash on Windows: source .venv/Scripts/activate
python -m pip install -r requirements-dev.txt
cp env.example.sh env.sh
# Populate env.sh with your own resource names and identity configuration.
source env.sh
az login
python -m pytest tests/ -v
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

For a fresh lab index, review the endpoints in the administrative scripts before running `python create_index.py` and `python ingest_documents.py`. The ingestion script uploads synthetic data and should not be pointed at a production index. Run `python evaluations/evaluate.py` with live Azure credentials and the synthetic dataset to exercise the evaluation gate.

Use `test_auth.py` for interactive Entra sign-in and authenticated requests. The API exposes `/healthz`, `/readyz` and protected `/ask`; `/whoami` is a development identity inspection endpoint.

## Operational notes

- A healthy process is not necessarily ready: the readiness check verifies token acquisition and search access, not actual model inference capacity.
- Increasing application replicas does not increase the shared downstream model TPM/RPM quota.
- Candidate revisions can be tested directly while receiving zero weighted traffic. Rollback changes traffic weights to a known-good revision without rebuilding an image.
- Changing environment variables requires a new process or revision; current tenant membership is static configuration.

## Scope and next steps

This is a production-oriented independent lab, not a commercial production deployment. Infrastructure was provisioned through the portal and Azure CLI. Terraform reproduction, isolated evaluation environments, dynamic authorization, private networking, comprehensive AI quality tests, SLOs/alerts, distributed rate limiting, retention and recovery exercises remain future work. The current pipeline evaluates source code before image build, and authenticated end-user smoke tests and promotion are manual.

