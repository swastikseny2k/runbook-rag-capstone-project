from runbook_rag.ingestion.models import Chunk, Document, SearchResult


def make_doc(content: str, doc_id: str = "cat/doc.md") -> Document:
    return Document(doc_id=doc_id, category="cat", title="Title", content=content)


def make_chunk(chunk_id: str, text: str = "text", section: str = "Overview") -> Chunk:
    return Chunk(
        chunk_id=chunk_id, doc_id=f"{chunk_id}.md", category="cat", title="Title",
        section=section, strategy="heading", chunk_index=0, text=text,
    )


def make_result(chunk_id: str, rank: int = 1, score: float = 1.0, method: str = "bm25") -> SearchResult:
    return SearchResult(chunk=make_chunk(chunk_id), score=score, rank=rank, method=method)
