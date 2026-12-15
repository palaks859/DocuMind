# Known Failure Modes & Mitigations

Documented from real runs on the 42-question golden evaluation set (`eval/results/ablation_report.json`) and unit test suite:

1. **RRF Rank Inflation on Unanswerable Queries (`rag-35`..`rag-42`):**
   - *Failure:* In our initial Hybrid RRF run, normalizing rank-1 RRF scores to `1.0` boosted out-of-scope queries (whose dense cosine similarity was ~`0.42`) above the `0.62` refusal threshold, dropping refusal accuracy from `87.5%` to `0.0%`.
   - *Mitigation:* Gated the RRF boost by `max(dense_similarity, normalized_bm25)` in `ai-service/app/reranker.py`, restoring `100.0%` refusal accuracy on unanswerable queries.

2. **Single-Pass Reranker Suppression on Multi-Hop Queries (`rag-17`..`rag-26`):**
   - *Failure:* In Stage 3 (`+ Cross-Encoder Reranker` without agent decomposition), comparative questions referencing two clauses caused single-query reranking to suppress the secondary clause below `0.62`, dropping answer accuracy from `100.0%` to `79.4%`.
   - *Mitigation:* Added `decompose_query` in `ai-service/app/agent.py` to split comparative/conjunctive queries into sub-queries and merge top hits across sub-queries, recovering answer accuracy to `91.2%`.

3. **Claim Verifier Over-Pruning on Markdown Extraction Bullets:**
   - *Failure:* Splitting draft answers strictly on `[.!?]` caused `verify_and_prune_claims` to treat structured extraction lines (`- **governing_law**: Delaware [S1]`) as low-overlap prose and prune valid extracted values.
   - *Mitigation:* Updated `verify_and_prune_claims` to split on newlines as well as sentence boundaries and strip field-label prefixes before token-overlap verification.

4. **Router Keyword Collision Between Multi-Hop and Extraction Queries:**
   - *Failure:* Queries like *"Compare the SLA uptime guarantee and the termination notice period"* initially routed to `extraction` because `"sla uptime"` was checked before multi-hop comparative markers.
   - *Mitigation:* Reordered `classify_query` in `ai-service/app/agent.py` so `multi_hop` comparative markers take precedence over single-document `extraction` keywords.

5. **Air-Gapped Cross-Encoder Model Cache Fallback:**
   - *Failure:* When `Xenova/ms-marco-MiniLM-L-6-v2` is absent from local `fastembed_cache` in offline environments, loading the ONNX cross-encoder fails.
   - *Mitigation:* Implemented a deterministic bigram + exact-numeric + dense-prior fallback scorer in `reranker.py` so offline CI and local runs remain reproducible at `<10 ms` p50 latency.