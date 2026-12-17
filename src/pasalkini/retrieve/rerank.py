"""Rerank search candidates with a cross-encoder (bge-reranker-v2-m3).

Needs the optional dependencies: `uv sync --extra rerank` (CPU torch + transformers). The model
(about 2.2 GB) is downloaded from Hugging Face on first use. It only reorders candidates the
date filter already allowed; it never adds one.
"""

from functools import lru_cache

from pasalkini.corpus import Chunk

MODEL = "BAAI/bge-reranker-v2-m3"
MAX_TOKENS = 512  # a pair longer than this is cut; the longest chunks are about 2,000 tokens
BATCH = 8


@lru_cache(maxsize=1)
def _load(model_name: str):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(model_name).eval()
    return torch, tokenizer, model


def rerank(
    query: str,
    hits: list[tuple[Chunk, float]],
    k: int,
    model_name: str = MODEL,
) -> list[tuple[Chunk, float]]:
    """The top-k of `hits` ordered by the cross-encoder's score for (query, chunk)."""
    if not hits:
        return []
    torch, tokenizer, model = _load(model_name)
    pairs = [(query, f"{chunk.title}\n{chunk.text}") for chunk, _ in hits]
    scores: list[float] = []
    with torch.inference_mode():
        for start in range(0, len(pairs), BATCH):
            batch = pairs[start : start + BATCH]
            encoded = tokenizer(
                [q for q, _ in batch],
                [d for _, d in batch],
                padding=True,
                truncation="only_second",
                max_length=MAX_TOKENS,
                return_tensors="pt",
            )
            scores.extend(model(**encoded).logits.view(-1).float().tolist())
    order = sorted(range(len(hits)), key=lambda i: -scores[i])[:k]
    return [(hits[i][0], scores[i]) for i in order]
