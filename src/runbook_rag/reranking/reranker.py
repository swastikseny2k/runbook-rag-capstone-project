from sentence_transformers import CrossEncoder
from runbook_rag.ingestion.models import SearchResult

class CrossEncoderReranker:

    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.model = CrossEncoder(model_name)

    def rerank(self, query: str, results: list[SearchResult], top_k: int = 5) -> list[SearchResult]:
        query = query.strip()
        if not query or top_k <= 0 or not results:
            return []
        
        pairs = []
        for result in results:
            pairs.append((query, result.chunk.text))

        scores = self.model.predict(pairs)

        sorted_results = sorted(
            zip(results, scores),
            key=lambda x: x[1], 
            reverse=True)[:top_k]

        return [SearchResult(
            chunk=result.chunk,
            score=float(score),
            rank=rank,
            method=f"{result.method}+rerank"
        ) for rank, (result, score) in enumerate(sorted_results, start=1)]