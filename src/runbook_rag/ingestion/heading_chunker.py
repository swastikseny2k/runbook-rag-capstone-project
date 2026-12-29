from runbook_rag.ingestion.models import Document, Chunk

class HeadingChunker:
    
    def chunk_document(self, doc: Document) -> list[Chunk]:
        chunks: list[Chunk] = []
        current_section: str = ""
        current_lines: list[str] = []
        in_code_block: bool = False

        for line in doc.content.splitlines():
            if line.strip().startswith("```"):
                in_code_block = not in_code_block
                current_lines.append(line)
                continue

            if not in_code_block and line.startswith("## "):
                chunk = self._make_chunk(
                    doc=doc,
                    section=current_section,
                    lines=current_lines,
                    chunk_index=len(chunks)
                )
                if chunk is not None:
                    chunks.append(chunk)
            
                current_section = line.removeprefix("## ").strip()
                current_lines = []
                continue

            if not in_code_block and line.startswith("# "):
                continue
        
            current_lines.append(line)

        last_chunk = self._make_chunk(
            doc=doc,
            section=current_section,
            lines=current_lines,
            chunk_index=len(chunks),
        )
        if last_chunk is not None:
            chunks.append(last_chunk)

        return chunks

    def _make_chunk(self, doc: Document, section: str, lines: list[str], chunk_index: int) -> Chunk | None:
        body:str = '\n'.join(lines).strip()
        
        if not body:
            return None

        section_name = section or "Overview"
        chunk_text = f"Runbook: {doc.title}\nSection: {section_name}\n\n{body}"
        
        return Chunk(
            chunk_id=f"{doc.doc_id}::heading::{chunk_index}",
            doc_id=doc.doc_id,
            category=doc.category,
            title=doc.title,
            section=section_name,
            strategy="heading",
            chunk_index=chunk_index,
            text=chunk_text
        )
