import json
from pathlib import Path
from runbook_rag.ingestion.models import SearchResult
from runbook_rag.ingestion.loader import Loader
from runbook_rag.ingestion.fixed_chunker import FixedChunker
from runbook_rag.retrieval.bm25 import BM25Retriever
from runbook_rag.retrieval.vector_store import VectorRetriever
from runbook_rag.retrieval.hybrid import HybridRetriever
from runbook_rag.reranking.reranker import CrossEncoderReranker
from runbook_rag.generation.answerer import RunbookAnswerer

class RunbookRagCli:
    def __init__(self, confidence_threshold: float = -4.53) -> None:
        self.docs = Loader().load_runbooks(Path("data/runbooks"))
        self.chunked_docs = [c for d in self.docs for c in FixedChunker().chunk_document(d)]
        self.vector_store = VectorRetriever(collection_name="runbooks_fixed")
        self.bm25 = BM25Retriever(self.chunked_docs)
        self.reranker = CrossEncoderReranker()
        self.hybrid = HybridRetriever(bm25=self.bm25, vector=self.vector_store, rrf_k=60, candidate_k=20)
        self.answerer = RunbookAnswerer()
        self.confidence_threshold = confidence_threshold


def main() -> None:
    cli = RunbookRagCli()
    while True:
        try:
            question = input("\nAsk a question (or 'quit' to exit): ").strip()
            if question.lower() in ["quit", "exit", "q"]:
                break
            if not question:
                continue
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")
            continue
        
        search_results: list[SearchResult] = cli.reranker.rerank(question, cli.hybrid.search(question, top_k=20), top_k=5)
        answer = cli.answerer.answer(question, search_results)
        confidence = "Low" if answer.confidence < cli.confidence_threshold else "High"
        print(answer.answer)
        print(f"\nConfidence : {confidence}")
        print(f"\nCitations : {json.dumps(answer.citations, indent=2)}")
