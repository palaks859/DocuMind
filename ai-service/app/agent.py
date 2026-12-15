import json
import re
import time
from typing import Iterator, List, Tuple
from app.config import settings
from app.extraction import evaluate_compliance_checklist, extract_structured_fields
from app.rag import REFUSAL_MESSAGE, _extractive_grounded_answer, _llm_grounded_answer, prepare_ranked_chunks
from app.reranker import _tokenize
from app.schemas import (
    AgentStepOut,
    AgentTraceOut,
    ChecklistCriterionInput,
    ComplianceEvaluateRequest,
    DocumentChunkInput,
    FieldExtractRequest,
    RagAnswerRequest,
    RagAnswerResponse,
    RagContextChunk,
)

MAX_AGENT_STEPS = 6
MAX_CONTEXT_CHARS = 14000


def classify_query(question: str) -> str:
    q = question.strip().lower()
    if any(k in q for k in ("comply", "compliance", "compliant", "audit", "violat", "meet requirement", "meets policy", "gdpr", "hipaa", "soc2", "iso 27001")):
        return "compliance_check"
    multi_hop_markers = (" compare ", " vs ", " versus ", " difference between ", " both ", " across ", " and also ", " as well as ")
    if any(m in f" {q} " for m in multi_hop_markers) or q.count("?") >= 2 or (" and " in q and len(q.split()) >= 11):
        return "multi_hop"
    if any(k in q for k in ("extract", "list all", "json", "table of", "governing law", "effective date", "liability cap", "key fields")):
        return "extraction"
    return "simple_lookup"


def decompose_query(question: str, route: str) -> List[str]:
    q = question.strip()
    if route != "multi_hop":
        return [q]

    # Split comparative or multi-clause questions into focused sub-queries
    parts = re.split(r"\b(?:and also|as well as|versus|vs\.?|while|whereas)\b|\?\s+", q, flags=re.IGNORECASE)
    cleaned = [p.strip(" ?.,") + "?" for p in parts if len(p.strip(" ?.,")) >= 8]
    if len(cleaned) >= 2:
        return cleaned[:3]

    and_parts = re.split(r"\s+and\s+", q, maxsplit=1, flags=re.IGNORECASE)
    if len(and_parts) == 2 and len(and_parts[0].split()) >= 4 and len(and_parts[1].split()) >= 4:
        return [and_parts[0].strip(" ?.,") + "?", and_parts[1].strip(" ?.,") + "?"]

    return [q]


def verify_and_prune_claims(answer: str, evidence_chunks: List[RagContextChunk]) -> Tuple[str, int, int]:
    """Verify every sentence in the generated answer against retrieved evidence chunks."""
    if not answer or not evidence_chunks:
        return answer, 0, 0

    evidence_text = " ".join(c.content for c in evidence_chunks).lower()
    evidence_tokens = set(_tokenize(evidence_text))
    evidence_numbers = set(re.findall(r"\b\d+(?:\.\d+)?%?\b", evidence_text))

    raw_units = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", answer.strip()) if s.strip()]
    verified: List[str] = []
    removed = 0

    for sent in raw_units:
        if sent.startswith("Extracted structured fields"):
            verified.append(sent)
            continue
        clean_sent = re.sub(r"\[S\d+\]|[*#-]", " ", sent).strip()
        # Strip structured field label prefix (e.g., "governing_law:") before checking value support
        if ":" in clean_sent and sent.lstrip().startswith("-"):
            clean_sent = clean_sent.split(":", 1)[1].strip()
        s_tokens = set(_tokenize(clean_sent))
        s_numbers = set(re.findall(r"\b\d+(?:\.\d+)?%?\b", clean_sent))

        if not s_tokens:
            verified.append(sent)
            continue

        overlap_ratio = len(s_tokens & evidence_tokens) / max(1, len(s_tokens))
        numbers_supported = s_numbers.issubset(evidence_numbers) if s_numbers else True

        if overlap_ratio >= 0.35 and numbers_supported:
            verified.append(sent)
        else:
            removed += 1

    if not verified:
        return REFUSAL_MESSAGE, len(raw_units), removed
    return " ".join(verified), len(raw_units), removed


def run_agentic_rag(request: RagAnswerRequest) -> RagAnswerResponse:
    steps: List[AgentStepOut] = []
    tools_invoked: List[str] = []
    guardrail_msg = None

    # Step 1: Route query
    t0 = time.perf_counter()
    route = classify_query(request.question)
    steps.append(AgentStepOut(
        step_index=1,
        stage="routing",
        tool_name="query_router",
        detail=f"Classified query intent as '{route}'",
        duration_ms=round((time.perf_counter() - t0) * 1000, 2),
        items_found=1,
    ))

    # Step 2: Decompose query if multi-hop
    t1 = time.perf_counter()
    sub_queries = decompose_query(request.question, route)
    steps.append(AgentStepOut(
        step_index=2,
        stage="decomposition",
        tool_name="query_decomposer",
        detail=f"Generated {len(sub_queries)} retrieval sub-quer{'y' if len(sub_queries) == 1 else 'ies'}",
        duration_ms=round((time.perf_counter() - t1) * 1000, 2),
        items_found=len(sub_queries),
    ))

    # Step 3: Execute search_docs across sub-queries with hybrid + reranking
    t2 = time.perf_counter()
    threshold = request.min_similarity if request.min_similarity is not None else settings.rag_min_similarity
    merged_by_id = {}
    for sq in sub_queries[:MAX_AGENT_STEPS - 3]:
        ranked_sq = prepare_ranked_chunks(
            question=sq,
            chunks=request.chunks,
            min_similarity=threshold,
            use_hybrid=request.use_hybrid,
            use_reranker=request.use_reranker,
            top_n=4,
        )
        for ch in ranked_sq:
            existing = merged_by_id.get(ch.chunk_id)
            if existing is None or ch.similarity_score > existing.similarity_score:
                merged_by_id[ch.chunk_id] = ch

    relevant = sorted(merged_by_id.values(), key=lambda c: c.similarity_score, reverse=True)[:5]
    tools_invoked.append("search_docs")
    steps.append(AgentStepOut(
        step_index=3,
        stage="retrieval",
        tool_name="search_docs",
        detail=f"Retrieved & reranked {len(relevant)} verified chunks across {len(sub_queries)} sub-queries",
        duration_ms=round((time.perf_counter() - t2) * 1000, 2),
        items_found=len(relevant),
    ))

    if not relevant:
        guardrail_msg = "insufficient_evidence_refusal"
        trace = AgentTraceOut(
            route=route,
            sub_queries=sub_queries,
            tools_invoked=tools_invoked,
            claims_checked=0,
            unsupported_claims_removed=0,
            guardrail_triggered=guardrail_msg,
            steps=steps,
        )
        return RagAnswerResponse(
            answer=REFUSAL_MESSAGE,
            found_answer=False,
            prompt_version=settings.rag_prompt_version,
            model_provider="openai-compatible" if settings.llm_api_key else "local-extractive",
            model_name=settings.llm_model if settings.llm_api_key else "bge-small-extractive-v1",
            citations=[],
            agent_trace=trace,
        )

    # Enforce character/token budget guardrail on context
    total_chars = 0
    budgeted_chunks: List[RagContextChunk] = []
    for ch in relevant:
        if total_chars + len(ch.content) > MAX_CONTEXT_CHARS and budgeted_chunks:
            guardrail_msg = "context_token_budget_trimmed"
            break
        budgeted_chunks.append(ch)
        total_chars += len(ch.content)

    # Step 4: Specialized tool execution (extract_fields / check_compliance / grounded synthesis)
    t3 = time.perf_counter()
    if route == "extraction":
        tools_invoked.append("extract_fields")
        doc_inputs = [
            DocumentChunkInput(
                chunk_id=c.chunk_id,
                chunk_index=c.chunk_index,
                page_number=c.page_number,
                page_start=c.page_start,
                page_end=c.page_end,
                section_heading=c.section_heading,
                content=c.content,
            )
            for c in budgeted_chunks
        ]
        ext = extract_structured_fields(
            FieldExtractRequest(
                schema_name="enterprise_contract_v1",
                document_filename=budgeted_chunks[0].document_filename,
                chunks=doc_inputs,
            )
        )
        found_fields = [f for f in ext.fields if f.field_value is not None]
        if found_fields:
            summary_lines = [f"- **{f.field_name}**: {f.field_value} [S1]" for f in found_fields[:6]]
            draft = _extractive_grounded_answer(request.question, budgeted_chunks)
            draft.answer = "Extracted structured fields from workspace documents:\n" + "\n".join(summary_lines)
        else:
            draft = (
                _llm_grounded_answer(request, budgeted_chunks)
                if (settings.llm_api_key and settings.llm_api_key.strip())
                else _extractive_grounded_answer(request.question, budgeted_chunks)
            )
    elif route == "compliance_check":
        tools_invoked.append("check_compliance")
        doc_inputs = [
            DocumentChunkInput(
                chunk_id=c.chunk_id,
                chunk_index=c.chunk_index,
                page_number=c.page_number,
                page_start=c.page_start,
                page_end=c.page_end,
                section_heading=c.section_heading,
                content=c.content,
            )
            for c in budgeted_chunks
        ]
        comp = evaluate_compliance_checklist(
            ComplianceEvaluateRequest(
                document_filename=budgeted_chunks[0].document_filename,
                criteria=[ChecklistCriterionInput(item_id="c1", criterion=request.question, description=request.question)],
                chunks=doc_inputs,
            )
        )
        draft = (
            _llm_grounded_answer(request, budgeted_chunks)
            if (settings.llm_api_key and settings.llm_api_key.strip())
            else _extractive_grounded_answer(request.question, budgeted_chunks)
        )
        if comp.results:
            r0 = comp.results[0]
            draft.answer = f"Compliance assessment ({r0.outcome}): {draft.answer}"
    else:
        tools_invoked.append("synthesize_grounded_answer")
        draft = (
            _llm_grounded_answer(request, budgeted_chunks)
            if (settings.llm_api_key and settings.llm_api_key.strip())
            else _extractive_grounded_answer(request.question, budgeted_chunks)
        )

    steps.append(AgentStepOut(
        step_index=4,
        stage="synthesis",
        tool_name=tools_invoked[-1],
        detail=f"Synthesized candidate answer using {tools_invoked[-1]}",
        duration_ms=round((time.perf_counter() - t3) * 1000, 2),
        items_found=len(draft.citations),
    ))

    # Step 5: Self-verification pass on claims vs. retrieved evidence
    t4 = time.perf_counter()
    verified_answer, claims_checked, claims_removed = verify_and_prune_claims(draft.answer, budgeted_chunks)
    if claims_removed > 0:
        guardrail_msg = f"pruned_{claims_removed}_unsupported_claims"
    still_found = draft.found_answer and (verified_answer != REFUSAL_MESSAGE)
    final_citations = draft.citations if still_found else []

    steps.append(AgentStepOut(
        step_index=5,
        stage="verification",
        tool_name="citation_verifier",
        detail=f"Verified {claims_checked} claims; pruned {claims_removed} unsupported statements",
        duration_ms=round((time.perf_counter() - t4) * 1000, 2),
        items_found=len(final_citations),
    ))

    trace = AgentTraceOut(
        route=route,
        sub_queries=sub_queries,
        tools_invoked=tools_invoked,
        claims_checked=claims_checked,
        unsupported_claims_removed=claims_removed,
        guardrail_triggered=guardrail_msg,
        steps=steps,
    )

    return RagAnswerResponse(
        answer=verified_answer,
        found_answer=still_found,
        prompt_version=draft.prompt_version,
        model_provider=draft.model_provider,
        model_name=draft.model_name,
        citations=final_citations,
        agent_trace=trace,
    )


def stream_agent_rag_events(request: RagAnswerRequest) -> Iterator[str]:
    """Yield SSE-formatted lines for step-by-step agent visibility and answer token streaming."""
    result = run_agentic_rag(request)
    if result.agent_trace:
        for step in result.agent_trace.steps:
            payload = json.dumps(step.model_dump())
            yield f"event: step\ndata: {payload}\n\n"

    # Stream answer tokens incrementally
    words = result.answer.split(" ")
    for i, word in enumerate(words):
        chunk = word if i == 0 else " " + word
        yield f"event: token\ndata: {json.dumps({'text': chunk})}\n\n"

    yield f"event: complete\ndata: {result.model_dump_json()}\n\n"