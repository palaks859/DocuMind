import json
import logging
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from app.chunker import chunk_pages
from app.config import settings
from app.embeddings import embed_texts
from app.extraction import evaluate_compliance_checklist, extract_structured_fields
from app.parsers import parse_document_bytes
from app.agent import run_agentic_rag, stream_agent_rag_events
from app.rag import generate_grounded_answer
from app.schemas import (
    ComplianceEvaluateRequest,
    ComplianceEvaluateResponse,
    EmbedRequest,
    EmbedResponse,
    FieldExtractRequest,
    FieldExtractResponse,
    IngestResponse,
    RagAnswerRequest,
    RagAnswerResponse,
    StorageIngestRequest,
)

app = FastAPI(
    title="DocuMind AI Service",
    version=settings.service_version,
    description="Document parsing, page-aware chunking, BGE-small embeddings, grounded RAG, extraction, and compliance microservice",
)

def verify_internal_token(x_internal_service_token: Optional[str] = Header(default=None)) -> None:
    expected = (settings.internal_service_token or "").strip()
    if expected and x_internal_service_token != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing X-Internal-Service-Token")

logger = logging.getLogger("documind.ai")
logging.basicConfig(level=logging.INFO, format="%(message)s")
_RATE_BUCKETS: Dict[str, Deque[float]] = defaultdict(deque)
RATE_LIMIT_PER_MIN = 120


@app.middleware("http")
async def rate_limit_and_log_middleware(request: Request, call_next):
    start = time.perf_counter()
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    bucket = _RATE_BUCKETS[client_ip]
    while bucket and now - bucket[0] > 60.0:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_PER_MIN:
        return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded (120 req/min)"})
    bucket.append(now)

    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
    logger.info(json.dumps({
        "service": "documind-ai-service",
        "method": request.method,
        "path": request.url.path,
        "status_code": response.status_code,
        "latency_ms": elapsed_ms,
    }))
    return response


@app.get("/health")
def health() -> dict:
    return {
        "status": "UP",
        "service": settings.service_name,
        "version": settings.service_version,
        "embedding_model": settings.embedding_model_name,
        "embedding_dimension": settings.embedding_dimension,
    }


@app.post("/api/v1/embeddings", response_model=EmbedResponse, dependencies=[Depends(verify_internal_token)])
def create_embeddings(payload: EmbedRequest) -> EmbedResponse:
    vectors = embed_texts(payload.texts, is_query=payload.is_query)
    return EmbedResponse(
        model=settings.embedding_model_name,
        revision=settings.embedding_model_revision,
        dimension=settings.embedding_dimension,
        embeddings=vectors,
    )


@app.post("/api/v1/rag/answer", response_model=RagAnswerResponse, dependencies=[Depends(verify_internal_token)])
def answer_question(payload: RagAnswerRequest) -> RagAnswerResponse:
    if payload.use_agent:
        return run_agentic_rag(payload)
    return generate_grounded_answer(payload)


@app.post("/api/v1/rag/stream", dependencies=[Depends(verify_internal_token)])
def stream_answer_question(payload: RagAnswerRequest) -> StreamingResponse:
    return StreamingResponse(stream_agent_rag_events(payload), media_type="text/event-stream")


@app.post("/api/v1/extract/fields", response_model=FieldExtractResponse, dependencies=[Depends(verify_internal_token)])
def extract_fields(payload: FieldExtractRequest) -> FieldExtractResponse:
    return extract_structured_fields(payload)


@app.post("/api/v1/compliance/evaluate", response_model=ComplianceEvaluateResponse, dependencies=[Depends(verify_internal_token)])
def evaluate_compliance(payload: ComplianceEvaluateRequest) -> ComplianceEvaluateResponse:
    return evaluate_compliance_checklist(payload)


@app.post("/api/v1/ingest/parse", response_model=IngestResponse, dependencies=[Depends(verify_internal_token)])
async def ingest_uploaded_file(
    file: UploadFile = File(...),
    chunk_size: Optional[int] = Form(None),
    chunk_overlap: Optional[int] = Form(None),
) -> IngestResponse:
    c_size = chunk_size or settings.default_chunk_size
    c_overlap = chunk_overlap if chunk_overlap is not None else settings.default_chunk_overlap

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        pages = parse_document_bytes(
            file_bytes=file_bytes,
            content_type=file.content_type or "application/octet-stream",
            filename=file.filename or "document",
        )
        chunks = chunk_pages(pages, chunk_size=c_size, chunk_overlap=c_overlap)
        if chunks:
            vectors = embed_texts([c.content for c in chunks], is_query=False)
            for chunk, vec in zip(chunks, vectors):
                chunk.embedding = vec
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return IngestResponse(
        filename=file.filename or "document",
        content_type=file.content_type or "application/octet-stream",
        page_count=len(pages),
        total_chunks=len(chunks),
        embedding_model=settings.embedding_model_name,
        embedding_model_revision=settings.embedding_model_revision,
        embedding_dimension=settings.embedding_dimension,
        chunks=chunks,
    )


@app.post("/api/v1/ingest/from-storage", response_model=IngestResponse, dependencies=[Depends(verify_internal_token)])
def ingest_from_local_storage(payload: StorageIngestRequest) -> IngestResponse:
    c_size = payload.chunk_size or settings.default_chunk_size
    c_overlap = payload.chunk_overlap if payload.chunk_overlap is not None else settings.default_chunk_overlap

    root = settings.storage_root_path
    target_path = (root / payload.storage_key).resolve()
    if not str(target_path).startswith(str(root)):
        raise HTTPException(status_code=400, detail="Invalid storage_key path traversal attempt.")
    if not target_path.is_file():
        raise HTTPException(status_code=404, detail=f"Stored file not found: {payload.storage_key}")

    try:
        file_bytes = target_path.read_bytes()
        pages = parse_document_bytes(
            file_bytes=file_bytes,
            content_type=payload.content_type,
            filename=payload.filename,
        )
        chunks = chunk_pages(pages, chunk_size=c_size, chunk_overlap=c_overlap)
        if chunks:
            vectors = embed_texts([c.content for c in chunks], is_query=False)
            for chunk, vec in zip(chunks, vectors):
                chunk.embedding = vec
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return IngestResponse(
        filename=payload.filename,
        content_type=payload.content_type,
        page_count=len(pages),
        total_chunks=len(chunks),
        embedding_model=settings.embedding_model_name,
        embedding_model_revision=settings.embedding_model_revision,
        embedding_dimension=settings.embedding_dimension,
        chunks=chunks,
    )

