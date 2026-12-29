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
import statistics

class CalibrationEvaluator:
    
    def load_questions(self, path: Path) -> list[dict]:
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        with open(path, "r") as f:
            return json.load(f)

    def __init__(self) -> None:
        self.docs = Loader().load_runbooks(Path("data/runbooks"))
        self.chunked_docs = [c for d in self.docs for c in FixedChunker().chunk_document(d)]
        self.vector_store = VectorRetriever(collection_name="runbooks_fixed")
        self.bm25 = BM25Retriever(self.chunked_docs)
        self.reranker = CrossEncoderReranker()
        self.hybrid = HybridRetriever(bm25=self.bm25, vector=self.vector_store, rrf_k=60, candidate_k=20)

    def top_score(self, question: str) -> float:
        search_results: list[SearchResult] = self.reranker.rerank(question, self.hybrid.search(question, top_k=20), top_k=1)
        return search_results[0].score if search_results else float(0)
        
    def calibrate(self):
        answerable_questions = self.load_questions(Path("data/eval/questions.json"))
        unanswerable_questions = self.load_questions(Path("data/eval/abstain_questions.json"))

        answerable_scores = [
            (self.top_score(q["question"]),q["question"]) for q in answerable_questions
        ]
        unanswerable_scores = [
            (self.top_score(q["question"]),q["question"]) for q in unanswerable_questions
        ]

        candidate_thresholds = []
        self.summarize(answerable_scores, "Answerable Questions")
        for score, question in sorted(answerable_scores)[:3]:
            print(f"  lowest:  [{score:+.2f}] {question}")
            candidate_thresholds.append(score)

        self.summarize(unanswerable_scores, "Unanswerable Questions")
        for score, question in sorted(unanswerable_scores, reverse=True)[:3]:
            print(f"  highest: [{score:+.2f}] {question}")
            candidate_thresholds.append(score)

        print("\n| Threshold | Answerable Kept | Unanswerable Rejected | Overall Acc |")
        print("| :---: | :---: | :---: | :---: |")
        max_acc = float("-inf")
        winning_threshold = 0.0
        for threshold in candidate_thresholds:
            kept = sum(1 for s, _ in answerable_scores if s >= threshold)
            rejected = sum(1 for s, _ in unanswerable_scores if s < threshold)
            overall_acc = (kept + rejected) / (len(answerable_scores) + len(unanswerable_scores))
            print(
                f"| {threshold:+.1f} "
                f"| {kept} "
                f"| {rejected} "
                f"| {overall_acc:.1%} |"
            )
            if max_acc < overall_acc:
                max_acc = overall_acc
                winning_threshold = threshold

        print(f"\nWinning threshold: {winning_threshold:.1f}")

        
        
    def summarize(self, items: list[tuple[float, str]], label: str) -> None:
        scores = [score for score, _ in items]
        print(f"\n=== {label} ({len(scores)} questions) ===")
        print(
            f"  min: {min(scores):+.2f} | "
            f"median: {statistics.median(scores):+.2f} | "
            f"max: {max(scores):+.2f}"
        )
        

if __name__ == "__main__":
    evaluator = CalibrationEvaluator()
    evaluator.calibrate()