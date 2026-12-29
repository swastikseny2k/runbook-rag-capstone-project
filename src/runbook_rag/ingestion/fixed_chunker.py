from runbook_rag.ingestion.models import Document, Chunk


class FixedChunker:

    def chunk_document(self, doc: Document, chunk_size: int = 600, chunk_overlap: int = 100) -> list[Chunk]:
        if chunk_size <= 0:
            raise ValueError("Chunk size must be positive")
        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("Chunk overlap must be non-negative and less than chunk size")
        
        text = doc.content
        step = chunk_size - chunk_overlap
        chunks: list[Chunk] = []
        
        for start in range(0, len(text), step):
            piece = text[start : start + chunk_size].strip()
            if not piece:
                continue
            
            chunk_index = len(chunks)
            chunks.append(Chunk(
                chunk_id = f"{doc.doc_id}::fixed::{chunk_index}",
                doc_id = doc.doc_id,
                category = doc.category,
                title = doc.title,
                section="unknown",
                strategy="fixed",
                chunk_index=chunk_index,
                text=piece
                ))
            if start + chunk_size >= len(text):
                break
        return chunks
