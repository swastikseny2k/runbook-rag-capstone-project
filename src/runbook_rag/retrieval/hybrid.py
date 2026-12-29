from runbook_rag.ingestion.models import Chunk, SearchResult
from runbook_rag.retrieval.bm25 import BM25Retriever
from runbook_rag.retrieval.vector_store import VectorRetriever

class HybridRetriever:

    def __init__(self, bm25: BM25Retriever, vector: VectorRetriever, rrf_k: int = 60, candidate_k: int = 20):
        if rrf_k <= 0 or candidate_k <= 0:
            raise ValueError("rrf_k and candidate_k must be positive integers")
        self.bm25 = bm25
        self.vector = vector
        self.rrf_k = rrf_k
        self.candidate_k = candidate_k

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        query = query.strip()
        if not query or top_k<=0:
            return []

        bm25_results = self.bm25.search(query, top_k=self.candidate_k)
        vector_results = self.vector.search(query, top_k=self.candidate_k)
        return self._fuse_rrf(
            bm25_results, 
            vector_results, 
            top_k=top_k
        )

    def _fuse_rrf(self, bm_results: list[SearchResult], vector_results: list[SearchResult], top_k: int) -> list[SearchResult]:
        rrf_scores: dict[str, float] = {}
        chunks_by_id: dict[str, Chunk] = {}

        for result in bm_results + vector_results:
            chunk_id = result.chunk.chunk_id
            chunks_by_id[chunk_id] = result.chunk
            rrf_scores[chunk_id] = rrf_scores.get(chunk_id, 0.0) + 1.0/(self.rrf_k + result.rank)

        ranked = sorted(
            rrf_scores.items(),
            key=lambda x: x[1],
            reverse=True
        )[:top_k]
        
        return [
            SearchResult(
                chunk=chunks_by_id[chunk_id],
                score=score,
                rank=rank,
                method="hybrid_rrf"
            )
            for rank, (chunk_id, score) in enumerate(ranked, start=1)
        ]
