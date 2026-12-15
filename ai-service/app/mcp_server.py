"""DocuMind MCP (Model Context Protocol) Tool Server.

Exposes DocuMind's grounded document search, agentic Q&A, and structured field extraction
over standard MCP JSON-RPC 2.0 (stdio or HTTP bridge) for external agent clients.
"""
import json
import sys
from typing import Any, Dict, List
from app.agent import run_agentic_rag
from app.extraction import extract_structured_fields
from app.reranker import apply_hybrid_rrf, rerank_chunks
from app.schemas import DocumentChunkInput, FieldExtractRequest, RagAnswerRequest, RagContextChunk

MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "documind_search_docs",
        "description": "Hybrid dense + lexical search with cross-encoder reranking over workspace chunks.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "chunks": {"type": "array", "items": {"type": "object"}},
                "top_n": {"type": "integer", "default": 5},
            },
            "required": ["question", "chunks"],
        },
    },
    {
        "name": "documind_ask_agent",
        "description": "Run DocuMind's multi-hop agentic RAG pipeline with query decomposition and claim verification.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "chunks": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["question", "chunks"],
        },
    },
    {
        "name": "documind_extract_fields",
        "description": "Extract structured enterprise contract or policy fields with page citations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "schema_name": {"type": "string", "default": "enterprise_contract_v1"},
                "document_filename": {"type": "string"},
                "chunks": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["document_filename", "chunks"],
        },
    },
]


def handle_mcp_request(req: Dict[str, Any]) -> Dict[str, Any]:
    req_id = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "documind-mcp", "version": "0.3.0"},
                "capabilities": {"tools": {}},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        if name == "documind_search_docs":
            chunks = [RagContextChunk(**c) for c in args.get("chunks", [])]
            ranked = rerank_chunks(args["question"], apply_hybrid_rrf(args["question"], chunks), top_n=int(args.get("top_n", 5)))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps([c.model_dump() for c in ranked])}]},
            }
        if name == "documind_ask_agent":
            rag_req = RagAnswerRequest(
                question=args["question"],
                chunks=[RagContextChunk(**c) for c in args.get("chunks", [])],
            )
            ans = run_agentic_rag(rag_req)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": ans.model_dump_json()}]},
            }
        if name == "documind_extract_fields":
            ext_req = FieldExtractRequest(
                schema_name=args.get("schema_name", "enterprise_contract_v1"),
                document_filename=args["document_filename"],
                chunks=[DocumentChunkInput(**c) for c in args.get("chunks", [])],
            )
            ext_res = extract_structured_fields(ext_req)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": ext_res.model_dump_json()}]},
            }
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}

    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}


def serve_stdio() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        response = handle_mcp_request(json.loads(line))
        sys.stdout.write(json.dumps(response) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    serve_stdio()