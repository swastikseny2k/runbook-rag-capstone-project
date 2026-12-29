from dataclasses import dataclass

@dataclass
class Document:
    doc_id: str
    category: str
    title: str
    content: str

@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    category: str
    title: str
    section: str
    strategy: str
    chunk_index: int
    text: str

@dataclass
class SearchResult:
    chunk: Chunk
    score: float
    rank: int
    method: str

@dataclass
class Answer:
    answer: str
    citations: list[str]
    confidence: float
    abstained: bool
    sources: list[SearchResult]