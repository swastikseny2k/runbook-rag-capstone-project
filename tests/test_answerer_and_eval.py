import unittest
from unittest.mock import patch

from runbook_rag.eval.evaluate import Evaluator
from runbook_rag.generation.answerer import RunbookAnswerer
from tests.helpers import make_result


class AnswererTest(unittest.TestCase):
    def setUp(self):
        for name in ("OpenAI", "load_dotenv"):
            patcher = patch(f"runbook_rag.generation.answerer.{name}")
            patcher.start()
            self.addCleanup(patcher.stop)
        self.answerer = RunbookAnswerer(model="test-model", confidence_threshold=-4.53)
        self.create = self.answerer.client.responses.create

    def test_low_score_abstains_without_calling_the_llm(self):
        answer = self.answerer.answer("q", [make_result("a", score=-10.0)])

        self.assertTrue(answer.abstained)
        self.assertEqual(answer.citations, [])
        self.create.assert_not_called()

    def test_no_results_abstains(self):
        self.assertTrue(self.answerer.answer("q", []).abstained)
        self.create.assert_not_called()

    def test_score_at_threshold_is_answered_with_citations(self):
        self.create.return_value.output_text = " Do this. "

        answer = self.answerer.answer("q", [make_result("a", score=-4.53)])

        self.assertFalse(answer.abstained)
        self.assertEqual(answer.answer, "Do this.")
        self.assertEqual(answer.citations, ["[a.md § Overview]"])
        self.assertIn("[a.md § Overview]", self.create.call_args.kwargs["input"])

    def test_llm_refusal_has_no_citations(self):
        self.create.return_value.output_text = "I don't know."

        answer = self.answerer.answer("q", [make_result("a", score=3.0)])

        self.assertTrue(answer.abstained)
        self.assertEqual(answer.citations, [])


class EvaluatorTest(unittest.TestCase):
    def setUp(self):
        self.evaluator = Evaluator()
        self.results = [make_result("x"), make_result("y")]

    def test_recall_and_reciprocal_rank(self):
        self.assertEqual(self.evaluator.recall_at_k(self.results, "y.md"), 1.0)
        self.assertEqual(self.evaluator.recall_at_k(self.results, "y.md", k=1), 0.0)
        self.assertEqual(self.evaluator.reciprocal_rank(self.results, "y.md"), 0.5)
        self.assertEqual(self.evaluator.reciprocal_rank(self.results, "z.md"), 0.0)

    def test_averages_over_questions(self):
        questions = [
            {"question": "q1", "expected_doc_id": "x.md"},
            {"question": "q2", "expected_doc_id": "z.md"},
        ]

        metrics = self.evaluator.evaluate_retriever(lambda q, k: self.results, questions)

        self.assertEqual(metrics, {"recall": 0.5, "reciprocal_rank": 0.5})
