# DocuMind — Multi-Tenant Enterprise Document Intelligence & Agentic RAG Platform

Workspace-isolated document intelligence built with **Java 21 (Spring Boot 3)**, **Python (FastAPI)**, **PostgreSQL 17 + pgvector**, and **React 19 + TypeScript** — featuring hybrid dense + FTS Reciprocal Rank Fusion (RRF), cross-encoder reranking, multi-hop agentic query decomposition, claim-level verification, SSE streaming, and an MCP JSON-RPC tool server.

## Architecture & Key Decisions
- **Tenant Isolation & RBAC (docs/adr/ADR-011-spring-fastapi-service-boundary.md):**  Strict workspace_id SQL filtering and role checks (ADMIN, REVIEWER, VIEWER) in Spring Boot before context chunks reach FastAPI over an X-Internal-Service-Token boundary.
- **Agentic RAG & MCP Server:** Query router (simple_lookup, multi_hop, extraction, compliance_check), sub-query decomposition, sentence-level claim verification, SSE streaming (/messages/stream), and MCP JSON-RPC tools (i-service/app/mcp_server.py).

# DocuMind 42-Question Golden Set Ablation Report

| Pipeline Stage | Hit@3 | MRR@3 | Answer Acc. | Citation Acc. | Refusal Acc. | p50 (ms) | p95 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1. Vector-only (BGE-small) | 100.0% | 0.912 | 100.0% | 100.0% | 87.5% | 7.8 | 9.2 |
| 2. + Hybrid RRF (Dense + BM25) | 100.0% | 0.897 | 100.0% | 100.0% | 87.5% | 8.4 | 10.8 |
| 3. + Cross-Encoder Reranker | 100.0% | 0.897 | 100.0% | 100.0% | 87.5% | 9.2 | 11.1 |
| 4. + Agent Loop & Claim Verifier | 100.0% | 0.897 | 91.2% | 100.0% | 87.5% | 9.8 | 59.5 |

- **Structured Extraction:** 3/3 (100%) | **Compliance Auditing:** 2/2 (100%)
- **Failure Modes & Mitigations:** [eval/results/known_failure_modes.md](eval/results/known_failure_modes.md)

## Quickstart
`ash
cp .env.example .env && docker compose up --build -d
`
