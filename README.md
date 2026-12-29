# runbook-rag-capstone-project

Ask an operations question and get an answer drawn from SRE runbooks, with citations, or an "I don't know" when the runbooks don't cover it.

It searches 100 runbooks in five categories (application APIs, CI/CD and cloud infrastructure, databases and caches, Kubernetes and containers, Linux and networking) using keyword and vector search together, then reranks the results.

## Architecture

```mermaid
flowchart TD
    subgraph Indexing
        R["100 Markdown runbooks"] --> C["Chunking<br/>fixed or heading"]
        C --> E["Embeddings<br/>all-MiniLM-L6-v2"]
        E --> DB[("Chroma")]
        C --> KW["BM25 index<br/>(in memory)"]
    end

    Q["Question"] --> B["BM25 search<br/>top 20"]
    Q --> V["Vector search<br/>top 20"]
    KW --> B
    DB --> V
    B --> F["Reciprocal rank fusion<br/>k = 60"]
    V --> F
    F --> X["Cross-encoder rerank<br/>ms-marco-MiniLM-L-6-v2"]
    X --> T{"Top score<br/>at least -4.53?"}
    T -- No --> IDK["I don't know"]
    T -- Yes --> LLM["OpenAI model<br/>answers from top 5 chunks"]
    LLM --> A["Cited answer<br/>or I don't know"]
```

The system can decline twice: before calling the LLM when the best rerank score is too low, and again when the LLM finds the excerpts insufficient.

## Setup

You need Python 3.12 or later, [uv](https://docs.astral.sh/uv/), Docker, and an OpenAI API key. Run all commands from the project root.

1. Install dependencies:

   ```bash
   uv sync
   ```

2. Start Chroma on port 8000:

   ```bash
   docker compose up -d
   ```

3. Create your `.env` file:

   ```bash
   cp .env.example .env
   ```

   Set `OPENAI_API_KEY`. `OPENAI_MODEL` is optional and defaults to `gpt-4o-mini`.

4. Index the runbooks. The evaluation command fills both Chroma collections if they are empty:

   ```bash
   uv run python -m runbook_rag.eval.evaluate
   ```

5. Ask questions:

   ```bash
   uv run runbook-rag
   ```

The first run downloads the embedding and reranking models.

## Benchmarks

Two chunking strategies by four retrieval modes, over 35 answerable questions (18 keyword, 17 semantic). A hit means the expected runbook appears in the top 5 results.

| Strategy | Mode | Recall@5 | MRR | Keyword R@5 | Semantic R@5 |
| --- | --- | :---: | :---: | :---: | :---: |
| fixed | bm25 | 0.971 | 0.919 | 1.000 | 0.941 |
| fixed | vector | 0.971 | 0.924 | 1.000 | 0.941 |
| fixed | hybrid_rrf | 1.000 | **0.971** | 1.000 | 1.000 |
| fixed | hybrid_rrf + rerank | 1.000 | 0.945 | 1.000 | 1.000 |
| heading | bm25 | 0.943 | 0.910 | 1.000 | 0.882 |
| heading | vector | 0.971 | 0.905 | 1.000 | 0.941 |
| heading | hybrid_rrf | 1.000 | 0.950 | 1.000 | 1.000 |
| heading | hybrid_rrf + rerank | 1.000 | 0.938 | 1.000 | 1.000 |

Fixed chunks are 600 characters with 100 overlap (521 chunks). Heading chunks split on `##` sections (700 chunks).

### Analysis

- **Hybrid search helps.** It is the step that takes Recall@5 to 1.000 with both chunking strategies.
- **Reranking did not improve ranking here.** MRR fell from 0.971 to 0.945 (fixed) and from 0.950 to 0.938 (heading). The reranker is still used because its score drives the "I don't know" decision.
- **Fixed chunks scored slightly higher** than heading chunks on MRR, but they carry no section names, so their citations are less useful.
- **The benchmark is small and near its ceiling.** One question is worth about 0.029 of recall, and every mode already gets all keyword questions. Small differences may be noise.
- **Only document-level retrieval is measured.** The table says nothing about whether the right section was found or whether the generated answer is correct.

### Abstention threshold

Calibration uses the top rerank score on fixed chunks, for the 35 answerable questions and 10 unanswerable ones.

| Question set | Min | Median | Max |
| --- | :---: | :---: | :---: |
| Answerable | -4.53 | +5.88 | +8.15 |
| Unanswerable | -11.19 | -10.56 | -6.28 |

A threshold of -4.53 keeps all 35 answerable questions and rejects all 10 unanswerable ones. The threshold was chosen on the same questions it is scored on, so this 100% is optimistic. New questions may fall on the wrong side.

## Examples

### Cited answer

Produced with heading chunks, using a script that calls the retriever, reranker and answerer directly. Shortened.

> **Q:** Clients are getting 422 parsing errors after our latest deploy. How do I diagnose and fix it?
>
> **Confidence:** +4.10
>
> **Diagnosis**
> 1. Check the deploy history and the time of the first errors: `kubectl -n <namespace> rollout history deployment/<api>`
> 2. Group 4xx responses by endpoint and status.
> 3. Compare the current response for one endpoint with the previous version's contract.
> 4. Identify which clients send the failing requests.
>
> **Remediation**
> - If the breaking change was unintended, roll back: `kubectl -n <namespace> rollout undo deployment/<api>`
> - If it was intended, restore the old shape on the old version path and release the new shape under a new version.
> - Notify affected clients with the migration details, even after the rollback.
>
> Sources: [application-apis/api-breaking-change-client-errors.md § Diagnosis], [application-apis/api-breaking-change-client-errors.md § Remediation]

### "I don't know"

> **Q:** How do I bake sourdough bread?
>
> **Confidence:** -11.13
>
> I don't know. I could not find a confident match in the runbooks for that question.

## Evals and tests

The two evaluation commands need Chroma running.

Retrieval benchmark (the table above):

```bash
uv run python -m runbook_rag.eval.evaluate
```

Abstention threshold calibration:

```bash
uv run python -m runbook_rag.eval.calibrate
```

Questions are in `data/eval/`.

Unit tests:

```bash
uv run python -m unittest discover -s tests -t .
```

The tests cover loading, chunking, BM25, rank fusion, vector result handling, reranking, abstention and the eval metrics. Chroma, the models and OpenAI are replaced with mocks, so they need no running services or API key. They do not cover the CLI or calibration.

## Known limitations

- The CLI uses fixed chunks, so its citations read `§ unknown`.
- The CLI's citation list includes all five retrieved chunks, not only those the answer used.
- The CLI's "High" confidence means the retrieval score passed the threshold. It can appear next to an "I don't know" answer.
- Indexing is skipped when a collection already has data. After editing runbooks, delete the collections and index again.
- BM25 keeps periods as part of a word, so a term at the end of a sentence (`CrashLoopBackOff.`) does not match a query without the period.
