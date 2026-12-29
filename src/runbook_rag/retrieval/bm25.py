from runbook_rag.ingestion.models import Chunk, SearchResult
import re
from rank_bm25 import BM25Okapi

class BM25Retriever:
    def __init__(self, chunks: list[Chunk]) -> None:

        if not chunks:
            raise ValueError("Chunks list cannot be empty")
        
        self.chunks = chunks
        tokenized_corpus = [self._tokenize(chunk.text) for chunk in chunks]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r"[a-z0-9_.-]+", text.lower())

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        query_tokens = self._tokenize(query)

        if not query_tokens or top_k <= 0:
            return []

        scores = self.bm25.get_scores(query_tokens)
        
        ranked_indices = sorted(
            enumerate(scores),
            key=lambda pair: pair[1],
            reverse=True
        )[:top_k]

        results: list[SearchResult] = []

        for rank, (idx, score) in enumerate(ranked_indices, start=1):
            if score <= 0:
                break
            results.append(
                SearchResult(
                    chunk=self.chunks[idx],
                    score=float(score),
                    rank=rank,
                    method="bm25"
                )
            )
        return results
