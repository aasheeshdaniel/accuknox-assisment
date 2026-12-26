# Problem Statement — Assignment 2

## 1. Self-Rating (LLM, Deep Learning, AI, ML)

Scale: **A** = can code independently | **B** = can code under supervision | **C** = have little or no understanding

| Area | Rating | Evidence & Honest Context |
| :--- | :---: | :--- |
| **LLM** | **A** | Independently built an end-to-end RAG pipeline and hallucination detector using Transformer embeddings, FLAN-T5, and evaluation metrics. Comfortable with prompt engineering, retrieval tuning, and structured tool/MCP workflows. |
| **ML** | **A** | Independently built and evaluated classical ML pipelines including XGBoost time-series forecasting, Isolation Forest anomaly detection for DDoS/surge filtering, feature engineering, and classification. |
| **AI** | **A** | Independently design applied AI workflows combining deterministic backend APIs, inference services, and feedback loops (e.g., closed-loop AIOps controller). |
| **Deep Learning** | **B** | Solid grasp of neural network fundamentals, backpropagation, loss functions, attention/Transformer mechanics, and fine-tuning pretrained models. For designing and training large custom architectures from scratch across distributed GPUs, I work best with senior review. |

---

## 2. Key Architectural Components of an LLM-Based Chatbot

Building a demo chatbot only takes an API call, but building a production enterprise chatbot requires treating the LLM as an **untrusted, non-deterministic component** surrounded by deterministic security and engineering controls.

![LLM Chatbot Architecture](./llm_chatbot_architecture.png)

### Component Breakdown

| Layer | Responsibility | Key Engineering & Security Considerations |
| :--- | :--- | :--- |
| **1. API Gateway & Identity** | Terminates TLS, authenticates users (JWT/OIDC), attaches tenant/role metadata, and enforces rate limits. | Prevents unauthenticated abuse, token-exhaustion (denial-of-wallet) attacks, and cross-tenant request spoofing. |
| **2. Input Guardrails (Prompt Firewall)** | Inspects incoming prompts before they reach the orchestrator. | Detects direct prompt injection / jailbreak attempts and runs DLP/PII redaction (API keys, credentials, customer PII) before text leaves the boundary. |
| **3. Orchestrator & Session Memory** | Manages conversation state, intent routing, context-window budgeting, and prompt assembly. | Separates short-term sliding window turns from summarized long-term memory; keeps system instructions isolated from untrusted user/document content. |
| **4. Secure RAG Pipeline** | Retrieves external knowledge via hybrid search (dense vectors + BM25 lexical search) and reranks top candidates. | Enforces **metadata RBAC pre-filtering** *before* nearest-neighbor search so users never retrieve chunks from documents they lack permission to read. |
| **5. Sandboxed Tool / MCP Runtime** | Executes external actions (DB queries, ticketing, cloud APIs, scripts) requested by the model. | Because prompt guardrails are probabilistic and can be bypassed (e.g., indirect prompt injection in retrieved text), tool execution needs **deterministic boundaries**: least-privilege RBAC per tool, proxy-injected credentials (the agent never sees raw API keys), and OS/container sandboxing (eBPF/LSM). |
| **6. LLM Inference Router** | Routes requests to self-hosted models (e.g., vLLM) or hosted APIs with fallbacks and token streaming. | Balances latency and cost (small fast models for classification/routing, larger models for synthesis) and enforces strict output token caps. |
| **7. Output Guardrails & Grounding** | Validates model output before streaming completion to the user. | Runs DLP leak checks, formats structured outputs safely, and checks grounding/citations against retrieved context to catch hallucinations. |
| **8. Telemetry, Evals & AI-DR** | Captures end-to-end traces (prompt, retrieved chunks, tool calls, latency, token spend, guardrail triggers). | Enables automated offline regression evaluation and real-time security alerting when an agent attempts anomalous tool calls or data exfiltration. |

---

## 3. Vector Databases: How They Work & Selection for a Hypothetical Problem

### How Vector Databases Work
Relational databases index exact values (B-Trees) and search engines index exact tokens (inverted indexes). Vector databases index **dense numerical embeddings** (typically 384 to 3,072 floating-point dimensions) produced by an embedding model so semantically similar text lands close together in vector space.

Because exact brute-force similarity search ($O(N \cdot d)$) becomes too slow at millions of records, vector databases use **Approximate Nearest Neighbor (ANN)** algorithms:
- **HNSW (Hierarchical Navigable Small World):** Multi-layer proximity graph. Delivers very fast queries and high recall, at the cost of higher RAM consumption.
- **IVF-PQ (Inverted File + Product Quantization):** Partitions vectors into clusters and compresses vectors into compact codes. Lower memory footprint and good for very large corpora, with a slight recall trade-off.
- **Distance Metrics:** Cosine similarity (most common for normalized text embeddings), dot product (inner product), or Euclidean distance ($L_2$).
- **Metadata Pre-Filtering vs. Post-Filtering:** In security-sensitive systems, **pre-filtering** (applying tenant/ACL filters during graph traversal) is essential. Post-filtering searches the whole index first and discards unauthorized results afterward, which can return empty results or create subtle side-channel issues.

### Hypothetical Problem Definition
**Problem:** *Multi-Tenant Enterprise AI Security Copilot*
- **Scale:** 10 million+ indexed documents across 500 enterprise tenants (cloud security policies, Kubernetes/KubeArmor YAML rules, CVE advisories, incident runbooks, and audit logs).
- **Query Pattern:** Needs both **semantic search** ("how do I block a container from reading AWS credentials?") and **exact lexical match** (specific strings like `CVE-2026-4192`, `CAP_SYS_ADMIN`, or file paths like `/etc/shadow`).
- **Hard Requirements:**
  1. Strict per-tenant and per-role access isolation (zero cross-tenant leakage).
  2. Sub-50ms p95 retrieval latency under concurrent load.
  3. **Self-hostable / air-gapped Kubernetes deployment** (enterprise and government security customers often prohibit sending internal runbooks or telemetry to a third-party SaaS vector DB).

### Candidate Comparison

| Criteria | Qdrant (Chosen) | Pinecone | pgvector (PostgreSQL) | Milvus |
| :--- | :--- | :--- | :--- | :--- |
| **Deployment** | Open-source, self-hosted (K8s / air-gapped) or Cloud | Managed SaaS only | Self-hosted inside existing PostgreSQL | Open-source, distributed K8s or Cloud |
| **Hybrid Search (Dense + Sparse)** | Native dense + sparse (BM25/SPLADE) in one engine | Supported (sparse-dense) | Requires combining with `tsvector` / pg_search | Supported |
| **RBAC / Tenant Pre-Filtering** | Strong filterable HNSW + tenant payload partitioning | Namespaces + metadata filtering | Full SQL `WHERE` / Row-Level Security | Partition keys + scalar filtering |
| **Memory & Performance** | Written in Rust; low latency, no GC pauses, binary/scalar quantization | Fast managed latency | Great up to ~1M–5M rows; heavier tuning at 10M+ high-QPS | Built for 100M–1B+ scale, heavier ops footprint |
| **Operational Complexity** | Low–Medium (single Rust binary / clean Helm chart) | Lowest (fully managed) | Very low if already on Postgres | High (etcd, MinIO, Pulsar/Kafka components) |

### Final Choice: **Qdrant**
For this specific problem, I would choose **Qdrant**:
1. **Air-Gapped & On-Premise Ready:** Unlike Pinecone (SaaS-only), Qdrant runs cleanly inside a customer's VPC or air-gapped Kubernetes cluster — a non-negotiable requirement for enterprise security workloads.
2. **Native Hybrid Search:** Security queries constantly mix natural language with exact identifiers (`CVE-*`, syscall names, IAM actions). Dense embeddings alone miss exact IDs; Qdrant combines dense + sparse vectors natively without maintaining a separate Elasticsearch cluster.
3. **Predictable Performance & Tenant Isolation:** Written in Rust (no JVM garbage-collection spikes), Qdrant's filterable HNSW index handles strict `tenant_id` and `role` pre-filtering cleanly, and scalar/binary quantization keeps memory costs manageable at 10M+ vectors.
4. **Honest Trade-Off Note:** If the problem were much smaller (under ~1M chunks) and the product already ran on PostgreSQL with strict transactional joins against relational tables, I would pick **pgvector** first to avoid adding another database to operate. Above 100M+ vectors with massive ingestion throughput, **Milvus** becomes more attractive despite its heavier infrastructure stack.
