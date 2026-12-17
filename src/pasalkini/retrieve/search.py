"""Build the search function a pipeline configuration asks for: dense, BM25, or both fused."""

from collections.abc import Callable

import numpy as np

from pasalkini.corpus import Chunk
from pasalkini.retrieve.dense import DenseIndex
from pasalkini.retrieve.hybrid import hybrid_keywords, reciprocal_rank_fusion
from pasalkini.retrieve.lexical import BM25Index

Hits = list[tuple[Chunk, float]]
Search = Callable[[Callable[[Chunk], bool] | None], Hits]

# Candidates taken from each ranking before fusion. A question in everyday words ('kontrak saya
# habis', 'gaji sesuai UMR') ranks the right article well in one ranking and far down the other;
# with 20 candidates it then counted in one only, and lost to articles that were mediocre in
# both. On the reworded development questions 20 finds an expected source in the top 5 for 30 of
# 37 questions, 50 for 32; the original questions are unchanged at 34 of 37.
FUSION_POOL = 50
PIECES_PER_HIT = 3  # raw hits fetched per hit wanted: several pieces of one article collapse


def whole_versions(hits: Hits, k: int) -> Hits:
    """Replace each ayat-level piece by the whole version it was cut from; keep the best rank of
    each. Chunks that are not pieces pass through unchanged."""
    seen: set[int] = set()
    whole: Hits = []
    for chunk, score in hits:
        chunk = getattr(chunk, "parent", None) or chunk
        if id(chunk) in seen:
            continue
        seen.add(id(chunk))
        whole.append((chunk, score))
    return whole[:k]


def make_search(
    retriever: str,
    k: int,
    dense: DenseIndex,
    query_vector: np.ndarray,
    lexical: BM25Index | None = None,
    query_text: str = "",
    rerank_pool: int = 0,
) -> Search:
    """A function of the date filter ('allowed') that returns the top-k chunks.

    rerank_pool > 0: take that many hybrid candidates (already date-filtered) and let the
    cross-encoder choose the top k among them."""
    keywords = hybrid_keywords(query_text) if retriever == "hybrid" else query_text

    def search(allowed: Callable[[Chunk], bool] | None) -> Hits:
        return whole_versions(raw_search(allowed, k * PIECES_PER_HIT), k)

    def raw_search(allowed: Callable[[Chunk], bool] | None, k: int) -> Hits:
        if retriever == "dense":
            return dense.search(query_vector, k, allowed)
        if lexical is None:
            raise ValueError(f"retriever '{retriever}' needs a BM25 index")
        if retriever == "bm25":
            return lexical.search(query_text, k, allowed)
        pool = max(k, FUSION_POOL)
        if rerank_pool:
            from pasalkini.retrieve.rerank import rerank

            candidates = reciprocal_rank_fusion(
                [
                    dense.search(query_vector, pool, allowed),
                    lexical.search(keywords, pool, allowed),
                ],
                max(k, rerank_pool),
            )
            return rerank(query_text, candidates, k)
        return reciprocal_rank_fusion(
            [dense.search(query_vector, pool, allowed), lexical.search(keywords, pool, allowed)],
            k,
        )

    return search
