from pathlib import Path
from runbook_rag.ingestion.models import Document

class Loader:
    
    def load_runbooks(self, runbooks_dir: Path):
        file_paths = runbooks_dir.rglob("*.md")

        runbooks: list[Document] = []

        for file_path in sorted(file_paths):
            if file_path.is_file():
                content = file_path.read_text(encoding="utf-8")

                doc_id = file_path.relative_to(runbooks_dir).as_posix()
                category = file_path.parent.name
                title = file_path.stem

                for line in content.splitlines():
                    if line.startswith("# "):
                        title = line.removeprefix("# ").strip()
                        break

                doc = Document(
                    doc_id=doc_id,
                    category=category,
                    title=title,
                    content=content
                )
                runbooks.append(doc)
        return runbooks
