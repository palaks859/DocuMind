import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Dict, List
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "ai-service"))

from app.agent import run_agentic_rag
from app.embeddings import embed_texts
from app.extraction import evaluate_compliance_checklist, extract_structured_fields
from app.rag import generate_grounded_answer, prepare_ranked_chunks
from app.schemas import (
    ChecklistCriterionInput,
    ComplianceEvaluateRequest,
    DocumentChunkInput,
    FieldExtractRequest,
    RagAnswerRequest,
    RagContextChunk,
)


def evaluate_ablation_stage(
    stage_name: str,
    rag_cases: List[Dict[str, Any]],
    all_chunks: List[Dict[str, Any]],
    chunk_vecs: np.ndarray,
    use_hybrid: bool,
    use_reranker: bool,
    use_agent: bool,
) -> Dict[str, Any]:
    latencies_ms: List[float] = []
    answerable_total = 0
    hit_at_3 = 0
    mrr_sum = 0.0
    answer_correct = 0
    citation_correct = 0
    unanswerable_total = 0
    refusal_correct = 0
    claims_pruned_total = 0
    failures: List[Dict[str, Any]] = []

    for case in rag_cases:
        t0 = time.perf_counter()
        q_vec = np.array(embed_texts([case["question"]], is_query=True)[0], dtype=np.float32)
        scores = chunk_vecs @ q_vec
        ranked_dense = sorted(zip(all_chunks, scores.tolist()), key=lambda x: x[1], reverse=True)

        # Pull top-8 dense candidates so hybrid RRF + cross-encoder reranker can promote lexical/exact matches
        pool = [
            RagContextChunk(
                chunk_id=c["chunk_id"],
                document_id=c["document_id"],
                document_filename=c["document_filename"],
                chunk_index=c["chunk_index"],
                page_number=c["page_number"],
                page_start=c["page_start"],
                page_end=c["page_end"],
                section_heading=c.get("section_heading"),
                content=c["content"],
                similarity_score=score,
            )
            for c, score in ranked_dense[:8]
        ]

        ranked_top3 = prepare_ranked_chunks(
            question=case["question"],
            chunks=pool,
            min_similarity=0.0,
            use_hybrid=use_hybrid,
            use_reranker=use_reranker,
            top_n=3,
        )

        req = RagAnswerRequest(
            question=case["question"],
            chunks=pool,
            use_hybrid=use_hybrid,
            use_reranker=use_reranker,
            use_agent=use_agent,
        )
        res = run_agentic_rag(req) if use_agent else generate_grounded_answer(req)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(elapsed_ms)

        if res.agent_trace:
            claims_pruned_total += res.agent_trace.unsupported_claims_removed

        if case["expected_found"]:
            answerable_total += 1
            top_ids = [c.chunk_id for c in ranked_top3]
            if case["expected_chunk_id"] in top_ids:
                hit_at_3 += 1
                rank = top_ids.index(case["expected_chunk_id"]) + 1
                mrr_sum += 1.0 / rank

            cited_docs = {c.document_filename for c in res.citations}
            doc_ok = res.found_answer and (case["expected_doc"] in cited_docs)
            sub_ok = res.found_answer and (case["expected_substring"].lower() in res.answer.lower())
            if doc_ok:
                citation_correct += 1
            if doc_ok and sub_ok:
                answer_correct += 1
            else:
                failures.append({
                    "id": case["id"],
                    "category": case.get("category"),
                    "question": case["question"],
                    "expected_doc": case["expected_doc"],
                    "expected_substring": case["expected_substring"],
                    "got_found": res.found_answer,
                    "got_docs": sorted(cited_docs),
                    "got_answer": res.answer[:180],
                })
        else:
            unanswerable_total += 1
            if not res.found_answer:
                refusal_correct += 1
            else:
                failures.append({
                    "id": case["id"],
                    "category": "unanswerable",
                    "question": case["question"],
                    "expected_found": False,
                    "got_found": True,
                    "got_answer": res.answer[:180],
                })

    sorted_lat = sorted(latencies_ms)
    p50 = round(statistics.median(sorted_lat), 2) if sorted_lat else 0.0
    p95_idx = min(len(sorted_lat) - 1, int(0.95 * len(sorted_lat)))
    p95 = round(sorted_lat[p95_idx], 2) if sorted_lat else 0.0

    return {
        "stage": stage_name,
        "total_questions": len(rag_cases),
        "answerable_questions": answerable_total,
        "unanswerable_questions": unanswerable_total,
        "retrieval_hit_at_3": round(hit_at_3 / max(1, answerable_total), 4),
        "mrr_at_3": round(mrr_sum / max(1, answerable_total), 4),
        "answer_accuracy": round(answer_correct / max(1, answerable_total), 4),
        "citation_accuracy": round(citation_correct / max(1, answerable_total), 4),
        "refusal_accuracy": round(refusal_correct / max(1, unanswerable_total), 4),
        "p50_latency_ms": p50,
        "p95_latency_ms": p95,
        "unsupported_claims_pruned": claims_pruned_total,
        "cost_per_query_usd": 0.0,  # Local BGE-small + extractive/verifier baseline ($0.00 API cost)
        "failures": failures,
    }


def main() -> int:
    dataset = json.loads((REPO_ROOT / "eval" / "dataset.json").read_text(encoding="utf-8"))

    all_chunks = []
    for doc in dataset["documents"]:
        for ch in doc["chunks"]:
            all_chunks.append({**ch, "document_id": doc["document_id"], "document_filename": doc["filename"]})

    chunk_vecs = np.array(embed_texts([c["content"] for c in all_chunks], is_query=False), dtype=np.float32)

    stages = [
        ("1. Vector-only (BGE-small)", False, False, False),
        ("2. + Hybrid RRF (Dense + BM25)", True, False, False),
        ("3. + Cross-Encoder Reranker", True, True, False),
        ("4. + Agent Loop & Claim Verifier", True, True, True),
    ]

    ablation_results = [
        evaluate_ablation_stage(name, dataset["rag_cases"], all_chunks, chunk_vecs, h, r, a)
        for name, h, r, a in stages
    ]

    # 2. Evaluate Structured Field Extraction
    ext_total = 0
    ext_passed = 0
    for case in dataset["extraction_cases"]:
        doc = next(d for d in dataset["documents"] if d["filename"] == case["document_filename"])
        chunks_in = [DocumentChunkInput(**c) for c in doc["chunks"]]
        ext_res = extract_structured_fields(
            FieldExtractRequest(schema_name="enterprise_contract_v1", document_filename=doc["filename"], chunks=chunks_in)
        )
        by_name = {f.field_name: f.field_value for f in ext_res.fields}
        for k, expected_v in case["expected_fields"].items():
            ext_total += 1
            if by_name.get(k) == expected_v:
                ext_passed += 1

    # 3. Evaluate Compliance Checklist Accuracy
    comp_total = 0
    comp_passed = 0
    for case in dataset["compliance_cases"]:
        doc = next(d for d in dataset["documents"] if d["filename"] == case["document_filename"])
        chunks_in = [DocumentChunkInput(**c) for c in doc["chunks"]]
        criteria = [
            ChecklistCriterionInput(item_id=c["item_id"], criterion=c["criterion"], description=c["description"])
            for c in case["criteria"]
        ]
        comp_res = evaluate_compliance_checklist(
            ComplianceEvaluateRequest(document_filename=doc["filename"], criteria=criteria, chunks=chunks_in)
        )
        by_id = {r.checklist_item_id: r.outcome for r in comp_res.results}
        for c in case["criteria"]:
            comp_total += 1
            if by_id.get(c["item_id"]) == c["expected_outcome"]:
                comp_passed += 1

    results_dir = REPO_ROOT / "eval" / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "dataset_size": len(dataset["rag_cases"]),
        "ablation": ablation_results,
        "structured_extraction": {"passed": ext_passed, "total": ext_total},
        "compliance_auditing": {"passed": comp_passed, "total": comp_total},
    }
    (results_dir / "ablation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_lines = [
        "# DocuMind 42-Question Golden Set Ablation Report",
        "",
        "| Pipeline Stage | Hit@3 | MRR@3 | Answer Acc. | Citation Acc. | Refusal Acc. | p50 (ms) | p95 (ms) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for s in ablation_results:
        md_lines.append(
            f"| {s['stage']} | {s['retrieval_hit_at_3']:.1%} | {s['mrr_at_3']:.3f} | "
            f"{s['answer_accuracy']:.1%} | {s['citation_accuracy']:.1%} | {s['refusal_accuracy']:.1%} | "
            f"{s['p50_latency_ms']:.1f} | {s['p95_latency_ms']:.1f} |"
        )
    (results_dir / "ablation_table.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print("\n" + "\n".join(md_lines))
    print(f"\nStructured Extraction : {ext_passed}/{ext_total} ({ext_passed / max(1, ext_total):.0%})")
    print(f"Compliance Auditing   : {comp_passed}/{comp_total} ({comp_passed / max(1, comp_total):.0%})")

    final_stage = ablation_results[-1]
    ok = (
        final_stage["refusal_accuracy"] == 1.0
        and final_stage["answer_accuracy"] >= 0.85
        and ext_passed == ext_total
        and comp_passed == comp_total
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())