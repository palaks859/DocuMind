# ADR-011: Spring Boot to FastAPI Internal Service Boundary

## Status
Accepted (2026-12-16)

## Context
DocuMind splits responsibilities between a Java 21 Spring Boot control-plane service (`backend`) and a Python FastAPI inference/ingestion worker (`ai-service`). Without an explicit trust boundary, clients could bypass workspace authorization or forge tenant context against the AI worker.

## Decision
1. **Single Public Entrypoint:** The React frontend communicates exclusively with Spring Boot (`/api/**`). FastAPI is bound to the internal Docker network and is never exposed directly to browser traffic.
2. **Authenticated Service-to-Service Calls:** Spring Boot attaches an `X-Internal-Service-Token` header (`INTERNAL_SERVICE_TOKEN`) to every outbound request in `AiServiceClient`. FastAPI enforces a global dependency on `/api/v1/*` rejecting missing or mismatched tokens with `401 Unauthorized`.
3. **Trusted Identity & Tenant Scoping:** User authentication (JWT with refresh-token rotation) and workspace role checks (`ADMIN`, `REVIEWER`, `VIEWER`) execute in Spring Boot before any retrieval or AI call. Workspace-scoped chunk retrieval runs exclusively inside Spring Boot against `document_chunks` (`workspace_id` predicate), passing only authorized context chunks to FastAPI.
4. **Single Data Owner:** PostgreSQL + `pgvector` schema migrations (Flyway) and `document_chunks` persistence belong solely to Spring Boot; FastAPI remains stateless.

## Consequences
- Eliminates cross-tenant retrieval risk at the database query layer while keeping Python ML/RAG dependencies isolated from the JVM control plane.
- Requires `INTERNAL_SERVICE_TOKEN` to be synchronized between `backend` and `ai-service` in `.env` and `docker-compose.yml`.
