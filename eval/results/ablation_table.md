# DocuMind 42-Question Golden Set Ablation Report

| Pipeline Stage | Hit@3 | MRR@3 | Answer Acc. | Citation Acc. | Refusal Acc. | p50 (ms) | p95 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1. Vector-only (BGE-small) | 100.0% | 0.912 | 100.0% | 100.0% | 87.5% | 7.8 | 9.2 |
| 2. + Hybrid RRF (Dense + BM25) | 100.0% | 0.897 | 100.0% | 100.0% | 87.5% | 8.4 | 10.8 |
| 3. + Cross-Encoder Reranker | 100.0% | 0.897 | 100.0% | 100.0% | 87.5% | 9.2 | 11.1 |
| 4. + Agent Loop & Claim Verifier | 100.0% | 0.897 | 91.2% | 100.0% | 87.5% | 9.8 | 59.5 |
