import json
from pathlib import Path
from runbook_rag.ingestion.models import SearchResult
from runbook_rag.ingestion.loader import Loader
from runbook_rag.ingestion.fixed_chunker import FixedChunker
from runbook_rag.ingestion.heading_chunker import HeadingChunker
from runbook_rag.retrieval.bm25 import BM25Retriever
from runbook_rag.retrieval.vector_store import VectorRetriever
from runbook_rag.retrieval.hybrid import HybridRetriever
from runbook_rag.reranking.reranker import CrossEncoderReranker

class Evaluator:
    
    def load_eval_questions(self, path: Path) -> list[dict]:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        with open(path, "r") as f:
            return json.load(f)
        
    def recall_at_k(self, results: list[SearchResult], expected_doc_id: str, k: int = 5) -> float:
        if not results:
            return 0.0
        
        for result in results[:k]:
            if result.chunk.doc_id == expected_doc_id:
                return 1.0
        return 0.0

    def reciprocal_rank(self, results: list[SearchResult], expected_doc_id: str, k: int = 5) -> float:
        if not results:
            return 0.0
        for i, result in enumerate(results[:k], start=1):
            if result.chunk.doc_id == expected_doc_id:
                return 1.0 / i
        return 0.0

    def evaluate_retriever(self, search_fn, questions: list[dict], k: int = 5) -> dict:

        recall = 0.0
        mrr = 0.0
        for question in questions:
            search_results = search_fn(question["question"], k)
            recall += self.recall_at_k(search_results, question["expected_doc_id"], k)
            mrr += self.reciprocal_rank(search_results, question["expected_doc_id"], k)

        return {
                "recall": recall/len(questions),
                "reciprocal_rank": mrr/len(questions)
            }
        
def main() -> None:
    docs = Loader().load_runbooks(Path("data/runbooks"))
    evaluator = Evaluator()
    questions = evaluator.load_eval_questions(Path("data/eval/questions.json"))
    reranker = CrossEncoderReranker()

    strategies = [
        ("fixed", [c for d in docs for c in FixedChunker().chunk_document(d)], "runbooks_fixed"),
        ("heading", [c for d in docs for c in HeadingChunker().chunk_document(d)], "runbooks_heading"),
    ]

    print("| Strategy | Mode | Recall@5 | MRR | Keyword R@5 | Semantic R@5 |")
    print("| --- | --- | :---: | :---: | :---: | :---: |")

    kw_qs = [q for q in questions if q["query_type"] == "keyword"]
    sem_qs = [q for q in questions if q["query_type"] == "semantic"]

    for strat_name, chunks, collection_name in strategies:
        bm25 = BM25Retriever(chunks)
        vector = VectorRetriever(collection_name=collection_name)
        if vector.count() == 0:
            vector.index_chunks(chunks)
        hybrid = HybridRetriever(bm25=bm25, vector=vector, rrf_k=60, candidate_k=20)

        modes = [
            ("bm25", lambda q, k, b=bm25: b.search(q, top_k=k)),
            ("vector", lambda q, k, v=vector: v.search(q, top_k=k)),
            ("hybrid_rrf", lambda q, k, h=hybrid: h.search(q, top_k=k)),
            ("hybrid_rrf + rerank", lambda q, k, h=hybrid: reranker.rerank(q, h.search(q, top_k=20), top_k=k)),
        ]

        for mode_name, fn in modes:
            overall = evaluator.evaluate_retriever(fn, questions, k=5)
            kw = evaluator.evaluate_retriever(fn, kw_qs, k=5)
            sem = evaluator.evaluate_retriever(fn, sem_qs, k=5)
            print(
                f"| {strat_name} | {mode_name} | {overall['recall']:.3f} | {overall['reciprocal_rank']:.3f} "
                f"| {kw['recall']:.3f} | {sem['recall']:.3f} |"
            )

if __name__ == "__main__":
    main()
