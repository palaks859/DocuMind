import math
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from app.schemas import RagContextChunk

_STOPWORDS = {
    "what", "when", "where", "which", "who", "whom", "whose", "why", "how",
    "does", "do", "did", "have", "has", "had", "from", "with", "that", "this",
    "these", "those", "the", "and", "for", "are", "was", "were", "been", "being",
    "into", "onto", "upon", "about", "under", "over", "between", "can", "could",
    "would", "should", "will", "shall", "may", "might", "must", "is", "in", "on",
    "at", "to", "of", "by", "as", "an", "be", "or", "if", "it", "its",
}


def _tokenize(text: str) -> List[str]:
    return [
        t.lower()
        for t in re.findall(r"[a-zA-Z0-9][a-zA-Z0-9._-]{1,}", text)
        if t.lower() not in _STOPWORDS
    ]


def compute_bm25_scores(query: str, documents: List[str], k1: float = 1.5, b: float = 0.75) -> List[float]:
    if not documents:
        return []
    q_tokens = _tokenize(query)
    if not q_tokens:
        return [0.0] * len(documents)

    tokenized_docs = [_tokenize(d) for d in documents]
    avg_dl = sum(len(d) for d in tokenized_docs) / max(1, len(tokenized_docs))
    n_docs = len(tokenized_docs)

    df: Dict[str, int] = {}
    for doc_toks in tokenized_docs:
        for tok in set(doc_toks):
            df[tok] = df.get(tok, 0) + 1

    scores: List[float] = []
    for doc_toks in tokenized_docs:
        dl = len(doc_toks)
        tf: Dict[str, int] = {}
        for tok in doc_toks:
            tf[tok] = tf.get(tok, 0) + 1

        score = 0.0
        for q_tok in q_tokens:
            if q_tok not in tf:
                continue
            n_q = df.get(q_tok, 0)
            idf = math.log(1.0 + (n_docs - n_q + 0.5) / (n_q + 0.5))
            freq = tf[q_tok]
            denom = freq + k1 * (1.0 - b + b * (dl / max(1.0, avg_dl)))
            score += idf * ((freq * (k1 + 1.0)) / max(1e-6, denom))
        scores.append(score)
    return scores


def apply_hybrid_rrf(question: str, chunks: List[RagContextChunk], rrf_k: int = 60) -> List[RagContextChunk]:
    if len(chunks) <= 1:
        return list(chunks)

    dense_ranked = sorted(range(len(chunks)), key=lambda i: chunks[i].similarity_score, reverse=True)
    dense_rank_map = {idx: rank + 1 for rank, idx in enumerate(dense_ranked)}

    bm25_scores = compute_bm25_scores(question, [c.content for c in chunks])
    lexical_ranked = sorted(range(len(chunks)), key=lambda i: bm25_scores[i], reverse=True)
    lexical_rank_map = {idx: rank + 1 for rank, idx in enumerate(lexical_ranked)}

    max_rrf = 2.0 / (rrf_k + 1)
    max_bm25 = max(bm25_scores) if bm25_scores else 0.0
    fused: List[Tuple[float, RagContextChunk]] = []
    for idx, chunk in enumerate(chunks):
        rrf_score = (1.0 / (rrf_k + dense_rank_map[idx])) + (1.0 / (rrf_k + lexical_rank_map[idx]))
        normalized_rrf = rrf_score / max_rrf
        lexical_strength = (bm25_scores[idx] / max_bm25) if max_bm25 > 0 else 0.0
        if lexical_strength > 0.0:
            delta = 0.08 * lexical_strength + 0.04 * normalized_rrf * lexical_strength
        else:
            delta = -0.06 if chunk.similarity_score < 0.70 else 0.0
        blended_score = round(max(0.0, min(1.0, chunk.similarity_score + delta)), 5)
        fused.append((blended_score, chunk.model_copy(update={"similarity_score": blended_score})))

    fused.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in fused]


@lru_cache(maxsize=1)
def _load_cross_encoder() -> Optional[object]:
    cache_dir = Path(os.environ.get("FASTEMBED_CACHE_PATH", Path.home() / ".cache" / "fastembed"))
    if not any(cache_dir.glob("*ms-marco-MiniLM*")):
        return None
    try:
        from fastembed.rerank.cross_encoder import TextCrossEncoder  # type: ignore
        return TextCrossEncoder(model_name="Xenova/ms-marco-MiniLM-L-6-v2", local_files_only=True)
    except Exception:
        return None


def rerank_chunks(question: str, chunks: List[RagContextChunk], top_n: int = 5) -> List[RagContextChunk]:
    if len(chunks) <= 1:
        return chunks[:top_n]

    encoder = _load_cross_encoder()
    if encoder is not None:
        try:
            ce_scores = list(encoder.rerank(question, [c.content for c in chunks]))
            rescored: List[Tuple[float, RagContextChunk]] = []
            for chunk, raw_logit in zip(chunks, ce_scores):
                prob = 1.0 / (1.0 + math.exp(-float(raw_logit)))
                combined = round(0.55 * chunk.similarity_score + 0.45 * prob, 5)
                rescored.append((combined, chunk.model_copy(update={"similarity_score": combined})))
            rescored.sort(key=lambda item: item[0], reverse=True)
            return [item[1] for item in rescored[:top_n]]
        except Exception:
            pass

    q_tokens = _tokenize(question)
    q_set = set(q_tokens)
    q_bigrams = {f"{q_tokens[i]} {q_tokens[i + 1]}" for i in range(len(q_tokens) - 1)}
    q_numbers = set(re.findall(r"\b\d+(?:\.\d+)?%?\b", question))

    rescored_fallback: List[Tuple[float, RagContextChunk]] = []
    for chunk in chunks:
        c_tokens = _tokenize(chunk.content)
        c_set = set(c_tokens)
        c_bigrams = {f"{c_tokens[i]} {c_tokens[i + 1]}" for i in range(len(c_tokens) - 1)}
        c_numbers = set(re.findall(r"\b\d+(?:\.\d+)?%?\b", chunk.content))

        unigram_cov = len(q_set & c_set) / max(1, len(q_set))
        bigram_cov = (len(q_bigrams & c_bigrams) / max(1, len(q_bigrams))) if q_bigrams else unigram_cov
        num_cov = (len(q_numbers & c_numbers) / max(1, len(q_numbers))) if q_numbers else 0.0

        cross_signal = 0.50 * unigram_cov + 0.35 * bigram_cov + 0.15 * num_cov
        if cross_signal >= 0.25:
            delta = 0.06 * cross_signal
        else:
            delta = -0.06 if chunk.similarity_score < 0.72 else 0.0
        combined = round(max(0.0, min(1.0, chunk.similarity_score + delta)), 5)
        rescored_fallback.append((combined, chunk.model_copy(update={"similarity_score": combined})))

    rescored_fallback.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in rescored_fallback[:top_n]]