import json
from fastapi.testclient import TestClient
from app.agent import classify_query, decompose_query, verify_and_prune_claims
from app.main import app
from app.mcp_server import handle_mcp_request
from app.schemas import RagContextChunk

client = TestClient(app, headers={"X-Internal-Service-Token": "documind-internal-dev-token-2026"})


def _sample_chunks():
    return [
        RagContextChunk(
            chunk_id="c1",
            document_id="d1",
            document_filename="Master_Service_Agreement.pdf",
            chunk_index=0,
            page_number=2,
            page_start=2,
            page_end=2,
            section_heading="Service Level Agreement",
            content="The Provider guarantees 99.95% monthly uptime availability for all production APIs.",
            similarity_score=0.84,
        ),
        RagContextChunk(
            chunk_id="c2",
            document_id="d2",
            document_filename="Security_Addendum.pdf",
            chunk_index=1,
            page_number=5,
            page_start=5,
            page_end=5,
            section_heading="Termination & Notice",
            content="Either party may terminate this Agreement for convenience upon 60 days prior written notice.",
            similarity_score=0.79,
        ),
    ]


def test_agent_router_and_multihop_decomposition():
    assert classify_query("What is the monthly uptime guarantee?") == "simple_lookup"
    assert classify_query("Compare the SLA uptime guarantee and the termination notice period") == "multi_hop"
    assert classify_query("Extract governing law and key fields") == "extraction"
    assert classify_query("Does the vendor comply with SOC2 policy requirements?") == "compliance_check"

    subs = decompose_query("Compare the SLA uptime guarantee versus the termination notice period", "multi_hop")
    assert len(subs) == 2


def test_claim_verifier_prunes_unsupported_claims():
    chunks = _sample_chunks()
    draft = (
        "The Provider guarantees 99.95% monthly uptime availability for all production APIs [S1]. "
        "Additionally, the vendor provides a $50 million quantum insurance bond in Antarctica [S1]."
    )
    verified, checked, removed = verify_and_prune_claims(draft, chunks)
    assert checked == 2
    assert removed == 1
    assert "99.95%" in verified
    assert "Antarctica" not in verified


def test_agentic_rag_endpoint_and_sse_stream():
    chunks = [c.model_dump() for c in _sample_chunks()]
    res = client.post(
        "/api/v1/rag/answer",
        json={
            "question": "Compare the monthly uptime guarantee versus the termination notice period",
            "chunks": chunks,
            "use_hybrid": True,
            "use_reranker": True,
            "use_agent": True,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["found_answer"] is True
    assert body["agent_trace"]["route"] == "multi_hop"
    assert len(body["agent_trace"]["steps"]) == 5

    stream_res = client.post(
        "/api/v1/rag/stream",
        json={"question": "What is the monthly uptime guarantee?", "chunks": chunks},
    )
    assert stream_res.status_code == 200
    assert "event: step" in stream_res.text
    assert "event: token" in stream_res.text
    assert "event: complete" in stream_res.text


def test_mcp_server_tools_list_and_call():
    tools_resp = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
    assert {"documind_search_docs", "documind_ask_agent", "documind_extract_fields"} <= tool_names

    call_resp = handle_mcp_request(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "documind_ask_agent",
                "arguments": {
                    "question": "What is the termination notice period?",
                    "chunks": [c.model_dump() for c in _sample_chunks()],
                },
            },
        }
    )
    parsed = json.loads(call_resp["result"]["content"][0]["text"])
    assert parsed["found_answer"] is True
    assert "60 days" in parsed["answer"]