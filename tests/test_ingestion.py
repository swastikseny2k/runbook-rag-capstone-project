import tempfile
import unittest
from pathlib import Path

from runbook_rag.ingestion.fixed_chunker import FixedChunker
from runbook_rag.ingestion.heading_chunker import HeadingChunker
from runbook_rag.ingestion.loader import Loader
from tests.helpers import make_doc


class LoaderTest(unittest.TestCase):
    def test_loads_markdown_recursively_in_sorted_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "b").mkdir()
            (root / "a").mkdir()
            (root / "b" / "two.md").write_text("no heading", encoding="utf-8")
            (root / "a" / "one.md").write_text("# First Runbook\nbody", encoding="utf-8")
            (root / "a" / "skip.txt").write_text("ignored", encoding="utf-8")

            docs = Loader().load_runbooks(root)

        self.assertEqual([d.doc_id for d in docs], ["a/one.md", "b/two.md"])
        self.assertEqual([d.category for d in docs], ["a", "b"])
        # Title comes from the H1, or the file name when there is none.
        self.assertEqual([d.title for d in docs], ["First Runbook", "two"])


class FixedChunkerTest(unittest.TestCase):
    def test_chunks_overlap_and_cover_the_text(self):
        chunks = FixedChunker().chunk_document(make_doc("abcdefghij"), chunk_size=4, chunk_overlap=1)

        self.assertEqual([c.text for c in chunks], ["abcd", "defg", "ghij"])
        self.assertEqual([c.chunk_index for c in chunks], [0, 1, 2])
        self.assertEqual(chunks[0].chunk_id, "cat/doc.md::fixed::0")

    def test_empty_document_has_no_chunks(self):
        self.assertEqual(FixedChunker().chunk_document(make_doc("")), [])

    def test_rejects_invalid_sizes(self):
        for size, overlap in [(0, 0), (10, -1), (10, 10)]:
            with self.subTest(size=size, overlap=overlap), self.assertRaises(ValueError):
                FixedChunker().chunk_document(make_doc("abc"), chunk_size=size, chunk_overlap=overlap)


class HeadingChunkerTest(unittest.TestCase):
    def test_splits_on_second_level_headings(self):
        doc = make_doc("# Title\nintro\n## Symptoms\nerrors\n## Empty\n## Diagnosis\ncheck logs")

        chunks = HeadingChunker().chunk_document(doc)

        self.assertEqual([c.section for c in chunks], ["Overview", "Symptoms", "Diagnosis"])
        self.assertEqual(chunks[1].text, "Runbook: Title\nSection: Symptoms\n\nerrors")

    def test_ignores_headings_inside_code_blocks(self):
        doc = make_doc("## Fix\n```bash\n## a comment\n# another\n```")

        chunks = HeadingChunker().chunk_document(doc)

        self.assertEqual(len(chunks), 1)
        self.assertIn("## a comment\n# another", chunks[0].text)
