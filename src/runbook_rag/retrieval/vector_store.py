from sentence_transformers import SentenceTransformer
import chromadb
from runbook_rag.ingestion.models import Chunk, SearchResult

class VectorRetriever:

    def __init__(self, collection_name: str, host: str = "localhost", port: int = 8000, model_name: str = "all-MiniLM-L6-v2"):
        self.client = chromadb.HttpClient(host=host, port=port)
        self.collection = self.client.get_or_create_collection(
            name=collection_name, metadata={"hnsw:space":"cosine"})
        self.model = SentenceTransformer(model_name)

    def index_chunks(self, chunks: list[Chunk], batch_size: int = 64) -> None:
        if not chunks:
            raise ValueError("No chunks to index.")
        if batch_size <= 0:
            raise ValueError("Batch size must be greater than 0.")
        
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start : start + batch_size]

            ids = [c.chunk_id for c in batch]
            texts = [c.text for c in batch]
            embeddings = self.model.encode(
                texts,
                normalize_embeddings=True
            ).tolist()

            metadatas = [
                {
                    "doc_id": c.doc_id,
                    "category": c.category,
                    "title": c.title,
                    "section": c.section,
                    "strategy": c.strategy,
                    "chunk_index": c.chunk_index
                }
                for c in batch
            ]

            self.collection.upsert(
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        if top_k <= 0:
            return []
        query = query.strip()
        if len(query) <=0:
            return []

        query_embedding = self.model.encode([query], normalize_embeddings=True).tolist()
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            include=["documents","metadatas","distances"]
        )
        
        if not results["documents"] or not results["documents"][0]:
            return []

        search_results: list[SearchResult] = []
        zipped = zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )

        for rank, (chunk_id, doc, metadata, distance) in enumerate(zipped, start=1):
            chunk = Chunk(
                chunk_id = chunk_id,
                doc_id = metadata["doc_id"],
                category = metadata["category"],
                title = metadata["title"],
                section = metadata["section"],
                strategy = metadata["strategy"],
                chunk_index = int(metadata["chunk_index"]),
                text = doc
            )

            search_results.append(SearchResult(
                chunk = chunk,
                rank = rank,
                score = 1.0 - float(distance),
                method = "vector"
            ))

        return search_results

    def count(self):
        return self.collection.count()
