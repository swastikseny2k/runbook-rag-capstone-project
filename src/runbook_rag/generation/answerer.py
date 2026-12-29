import os
from dotenv import load_dotenv
from openai import OpenAI
from runbook_rag.ingestion.models import Answer, SearchResult

class RunbookAnswerer:
    def __init__(self, model: str | None = None, confidence_threshold: float = -4.53):
        load_dotenv()
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.confidence_threshold = confidence_threshold
        self.client = OpenAI()

    def _format_context(self, results: list[SearchResult]) -> str:
        search_result_str = ""
        for res in results:
            search_result_str += "\n\n---\n\n"

            search_result_str += f"[{res.chunk.doc_id} § {res.chunk.section}] \n"
            search_result_str += f"{res.chunk.text}"

            search_result_str += "\n\n---\n\n" 
        
        return search_result_str

    def answer(self, question: str, results: list[SearchResult]) -> Answer:
        top_score = results[0].score if results else float('-inf')
        
        if not results or top_score < self.confidence_threshold:
            return Answer(
                answer="I don't know. I could not find a confident match in the runbooks for that question.",
                citations=[], 
                confidence=top_score, 
                abstained=True, 
                sources=results
            )
        
        llm_instructions = """
        You are an expert site reliability engineer. Your task is to answer questions about runbooks following below rules.
        1. Answer only using the provided runbook excerpts; do not use outside knowledge.
        2. Cite the source document and section inline for every claim/step using the exact [doc_id § section] label from the context.
        3. If the excerpts do not contain enough information to answer, reply "I don't know".
        """
        
        answer_text = self.client.responses.create(
            model=self.model,
            temperature=0,
            instructions=llm_instructions,
            input=f"Runbook excerpts:\n{self._format_context(results)}\n\nQuestion: {question}"
        ).output_text.strip()

        abstained = answer_text.lower().startswith("i don't know")

        return Answer(
            answer=answer_text,
            citations=[] if abstained else [f"[{res.chunk.doc_id} § {res.chunk.section}]" for res in results], 
            confidence=top_score, 
            abstained=abstained, 
            sources=results
        )

    
    
