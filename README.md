# DocuMind — Enterprise Document Intelligence Platform

DocuMind is a multi-service, full-stack Document Intelligence and Retrieval-Augmented Generation (RAG) platform designed for enterprise contracts, SLAs, and compliance workflows. It combines role-based workspace governance, page-aware document ingestion, pgvector semantic retrieval, citation-grounded Q&A with evidence refusal, schema-driven structured field extraction, and automated compliance checklist auditing with human-in-the-loop review.

## Architecture

| Service | Stack | Port | Responsibilities |
| :--- | :--- | :--- | :--- |
| **Frontend (frontend/)** | React 19, TypeScript, Vite 6, Tailwind CSS 4, Nginx | 3000 | Split-pane document studio, workspace switcher, evidence viewer, grounded chat, extraction & compliance review UI |
| **Core API (backend/)** | Java 21+, Spring Boot 4.1, Spring Security (JWT), Flyway | 8080 | Open user registration & auth, RBAC (ADMIN / REVIEWER / VIEWER), document lifecycle, audit logs, orchestration |
| **AI Service (ai-service/)** | Python, FastAPI, PyMuPDF, python-docx, fastembed (BAAI/bge-small-en-v1.5) | 8001 | PDF/DOCX/TXT parsing, page-aware chunking, 384-d embeddings, grounded RAG synthesis, field extraction, compliance scoring |
| **Database (postgres)** | PostgreSQL 17 + pgvector (HNSW index) | 5432 | Relational state, Flyway migrations (V1-V3), vector similarity search, audit trail |

## Key Features

- **Open Registration & JWT Auth:** Any user can register an account (/api/v1/auth/register) with BCrypt password hashing, short-lived JWT access tokens, and rotating opaque refresh tokens.
- **Workspace Governance & RBAC:** Multi-workspace isolation with ADMIN, REVIEWER, and VIEWER roles plus full workspace audit logging.
- **Page-Aware Ingestion & Semantic Search:** Parses PDF, DOCX, and TXT files into page-numbered chunks indexed with pgvector HNSW cosine similarity.
- **Citation-Grounded Q&A & Refusal:** Answers questions strictly from workspace documents with inline [S1] chunk citations and refuses out-of-scope queries when evidence is missing.
- **Structured Extraction & Compliance Auditing:** Extracts schema fields (enterprise_contract_v1) and evaluates compliance checklists with confidence scores, source snippets, and human approve/reject/override controls.

## Quickstart (Docker Compose)

1. **Configure Environment (Optional):**
   Create a .env file in the repository root if you want to connect an OpenAI-compatible LLM endpoint (works out of the box in deterministic local extraction/grounded mode without an external key):
   - POSTGRES_DB=documind
   - POSTGRES_USER=documind
   - POSTGRES_PASSWORD=documind_dev_password
   - JWT_SECRET=change-this-dev-secret-key-at-least-32-bytes-long-2026
   - LLM_API_KEY=
   - LLM_BASE_URL=https://api.openai.com/v1
   - LLM_MODEL=gpt-4o-mini

2. **Build & Launch All Services:**
   docker compose up --build -d

3. **Endpoints:**
   - Web UI: localhost:3000
   - Backend Swagger UI: localhost:8080/swagger-ui.html
   - AI Service OpenAPI Docs: localhost:8001/docs

## Running Tests & Evaluation Suite

- **Backend Tests (JUnit 5 + Mockito):** ./backend/mvnw -f backend/pom.xml test
- **Frontend Tests (Vitest):** cd frontend && npm install && npm test
- **AI Service Unit Tests & Evaluation Scorecard:** pytest ai-service/tests -v && python eval/run_eval.py

## License

MIT
