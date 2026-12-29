import unittest
from unittest.mock import MagicMock, patch

from runbook_rag.reranking.reranker import CrossEncoderReranker
from runbook_rag.retrieval.bm25 import BM25Retriever
from runbook_rag.retrieval.hybrid import HybridRetriever
from runbook_rag.retrieval.vector_store import VectorRetriever
from tests.helpers import make_chunk, make_result


class BM25Test(unittest.TestCase):
    def setUp(self):
        self.retriever = BM25Retriever([
            make_chunk("redis", "redis memory eviction"),
            make_chunk("postgres", "postgres replication lag"),
            make_chunk("k8s", "kubernetes pod restart"),
        ])

    def test_returns_only_matching_chunks(self):
        results = self.retriever.search("Replication LAG", top_k=3)

        self.assertEqual([r.chunk.chunk_id for r in results], ["postgres"])
        self.assertEqual((results[0].rank, results[0].method), (1, "bm25"))

    def test_blank_query_or_zero_top_k_returns_nothing(self):
        self.assertEqual(self.retriever.search("   "), [])
        self.assertEqual(self.retriever.search("redis", top_k=0), [])

    def test_rejects_empty_corpus(self):
        with self.assertRaises(ValueError):
            BM25Retriever([])


class HybridTest(unittest.TestCase):
    def setUp(self):
        self.bm25 = MagicMock()
        self.vector = MagicMock()
        self.bm25.search.return_value = [make_result("a", 1), make_result("b", 2)]
        self.vector.search.return_value = [make_result("b", 1), make_result("c", 2)]
        self.hybrid = HybridRetriever(self.bm25, self.vector, rrf_k=60, candidate_k=20)

    def test_fuses_by_reciprocal_rank(self):
        results = self.hybrid.search("query", top_k=3)

        self.assertEqual([r.chunk.chunk_id for r in results], ["b", "a", "c"])
        self.assertAlmostEqual(results[0].score, 1 / 62 + 1 / 61)
        self.assertEqual([r.rank for r in results], [1, 2, 3])
        self.bm25.search.assert_called_once_with("query", top_k=20)
        self.vector.search.assert_called_once_with("query", top_k=20)

    def test_blank_query_skips_both_retrievers(self):
        self.assertEqual(self.hybrid.search("  "), [])
        self.bm25.search.assert_not_called()
        self.vector.search.assert_not_called()

    def test_rejects_non_positive_settings(self):
        with self.assertRaises(ValueError):
            HybridRetriever(self.bm25, self.vector, rrf_k=0)


class VectorTest(unittest.TestCase):
    def setUp(self):
        for name in ("chromadb.HttpClient", "SentenceTransformer"):
            patcher = patch(f"runbook_rag.retrieval.vector_store.{name}")
            patcher.start()
            self.addCleanup(patcher.stop)
        self.retriever = VectorRetriever("test")

    def test_converts_distance_to_similarity(self):
        self.retriever.collection.query.return_value = {
            "ids": [["id1"]],
            "documents": [["body"]],
            "metadatas": [[{
                "doc_id": "d.md", "category": "c", "title": "t",
                "section": "s", "strategy": "heading", "chunk_index": 2,
            }]],
            "distances": [[0.25]],
        }

        (result,) = self.retriever.search("query")

        self.assertEqual((result.score, result.rank, result.method), (0.75, 1, "vector"))
        self.assertEqual((result.chunk.doc_id, result.chunk.text), ("d.md", "body"))

    def test_blank_query_does_not_hit_the_database(self):
        self.assertEqual(self.retriever.search("  "), [])
        self.retriever.collection.query.assert_not_called()

    def test_indexing_nothing_is_an_error(self):
        with self.assertRaises(ValueError):
            self.retriever.index_chunks([])


class RerankerTest(unittest.TestCase):
    def setUp(self):
        patcher = patch("runbook_rag.reranking.reranker.CrossEncoder")
        self.model = patcher.start().return_value
        self.addCleanup(patcher.stop)

    def test_reorders_by_model_score_without_mutating_input(self):
        candidates = [make_result("a", 1, method="hybrid_rrf"), make_result("b", 2, method="hybrid_rrf")]
        self.model.predict.return_value = [-1.0, 5.0]

        results = CrossEncoderReranker().rerank("query", candidates, top_k=1)

        self.assertEqual([r.chunk.chunk_id for r in results], ["b"])
        self.assertEqual((results[0].score, results[0].rank), (5.0, 1))
        self.assertEqual(results[0].method, "hybrid_rrf+rerank")
        self.assertEqual([r.rank for r in candidates], [1, 2])

    def test_empty_input_returns_nothing(self):
        self.assertEqual(CrossEncoderReranker().rerank("query", []), [])
        self.model.predict.assert_not_called()
