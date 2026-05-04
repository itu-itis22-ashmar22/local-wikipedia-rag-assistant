# Demo script — 5-minute video

This script is meant to be read aloud while screen-recording with Loom or an unlisted YouTube upload. Total target time is 5 minutes.

## Pre-recording checklist

- [ ] Ollama installed and running (`ollama serve` in its own terminal).
- [ ] Models pulled: `ollama pull llama3.2:3b` and `ollama pull nomic-embed-text`.
- [ ] Virtual environment activated and `pip install -r requirements.txt` done.
- [ ] Data already ingested at least once (`python scripts/ingest_wikipedia.py`).
- [ ] Chunks already built (`python scripts/build_chunks.py`).
- [ ] Vector store already built (`python scripts/build_vector_store.py`).
- [ ] Streamlit app already running (`streamlit run app.py`) on `http://localhost:8501`.
- [ ] Browser tab open at the Streamlit app.
- [ ] Terminal tab open at the project root.
- [ ] Editor / file explorer open at the project root.
- [ ] Screen recorder ready (Loom). Microphone tested.
- [ ] GitHub repo page (or the `README.md`) open in another tab.

## Terminal commands to demonstrate

```
python scripts/ingest_wikipedia.py
python scripts/build_chunks.py
python scripts/build_vector_store.py
python scripts/test_retrieval.py
python scripts/test_rag.py
streamlit run app.py
```

If the live ingestion / vector-store rebuild would take more than ~30 seconds during the recording, show the command, then point at the already-populated `data/raw/` and `data/chroma/` folders to prove the pipeline ran. Explain the command clearly even if you do not run it live.

---

## Timestamped structure

### 0:00–0:30 — Intro

Show the Streamlit app's title in the browser.

> Hello, this is my Project 3 submission. I built a Local Wikipedia RAG Assistant that runs fully on localhost. It answers questions about famous people and famous places using only locally ingested Wikipedia data, local embeddings, a local Chroma vector store, and a local Ollama language model. There is no external LLM API anywhere in the system.

### 0:30–1:10 — System overview

Switch to the file explorer or `docs/architecture.md`.

> The pipeline has five stages. We download Wikipedia pages, save them locally, split them into overlapping chunks, embed each chunk with `nomic-embed-text` through Ollama, and store the embeddings in Chroma with metadata for type, entity, source URL, title, and chunk index. At query time, a small rule-based classifier decides whether the question is about a person, a place, both, or unknown. The retriever applies a metadata filter and pulls the top-five chunks. Those chunks are dropped into a strict grounded prompt and answered by `llama3.2:3b`, also running through Ollama.

### 1:10–1:45 — Repository walk-through

Show the GitHub repo file tree (or the local file tree) and the README.

> The repository ships with the assignment-required files: `README.md`, `Product_prd.md`, and `recommendation.md`. The main app is `app.py`. The `scripts/` folder has one CLI script per pipeline stage so each step is easy to run and inspect. The `src/` package contains the actual modules: ingestor, chunker, embeddings, vector store, classifier, retriever, generator, and `rag_pipeline.py`. The README contains every command needed to run the project locally.

### 1:45–2:20 — Ingestion, chunking, vector store

Switch to the terminal and either run the commands or show the existing output.

```
python scripts/ingest_wikipedia.py
python scripts/build_chunks.py
python scripts/build_vector_store.py
```

> The ingestion script downloads Wikipedia pages for the 20 required people and 20 required places. The chunker splits the cleaned text into 1200-character chunks with a 200-character overlap so the embedder always sees enough context. The vector-store script embeds every chunk with Ollama and writes them into one Chroma collection — Option B from the assignment, where the metadata says whether each chunk is about a person or a place.

### 2:20–3:40 — Live question answering

Switch to the Streamlit app. For each question, point at the **Sources used** expander and, where useful, tick **Show retrieved context**.

Ask:

1. "Who was Albert Einstein and what is he known for?"
2. "Where is the Eiffel Tower located?"
3. "Which famous place is located in Turkey?" (this should retrieve Hagia Sophia).
4. "Compare Albert Einstein and Nikola Tesla."

For each answer, point out:
- the classification line under the answer,
- the entities listed in the **Sources used** panel,
- (for at least one question) the actual retrieved text inside **Retrieved context** to show the answer is grounded.

### 3:40–4:10 — Failure case

Ask: "Who is the president of Mars?"

> Watch what happens when the corpus does not contain the answer.

Expect the model to reply with "I don't know based on the local Wikipedia data." Explain that this is the exact fallback string the prompt forces the model to use when the retrieved context cannot support the answer.

### 4:10–4:40 — Technical decisions

> A few decisions worth calling out. First, I used one Chroma collection with metadata instead of two separate stores, because the assignment explicitly allows metadata filtering and a single collection makes mixed and comparison queries trivial. Second, the query classifier is rule-based — entity-name match first, then person/place keyword hints — because the assignment allows that and it keeps the demo explainable. Third, `llama3.2:3b` is the default generation model because it actually fits on a normal laptop and still follows grounded-prompt instructions. Fourth, `nomic-embed-text` runs through Ollama so the entire RAG loop stays local. Streamlit gives us a chat UI in a single file with no extra infrastructure.

### 4:40–5:00 — Tradeoffs and improvements

> Tradeoffs: a 3B local model is slower than a hosted model and occasionally over-summarizes. The rule-based classifier is intentionally simple. Retrieval is dense top-k only; there is no reranker. The system can only answer about the entities listed in `entities.py`. Possible improvements include hybrid retrieval, a learned reranker, streaming responses, citation highlighting, and an evaluation harness so I can compare chunking and model choices objectively. Thanks for watching.

---

## Screen actions checklist

| Time | What to show |
| --- | --- |
| 0:00–0:30 | Streamlit app title and intro caption |
| 0:30–1:10 | `docs/architecture.md` or the README architecture section |
| 1:10–1:45 | GitHub / file tree + README |
| 1:45–2:20 | Terminal commands and `data/raw`, `data/processed`, `data/chroma` folders |
| 2:20–3:40 | Streamlit chat with the four live questions |
| 3:40–4:10 | Streamlit chat showing the "I don't know" answer |
| 4:10–5:00 | README design-decisions section / `recommendation.md` |

## Demo safety checklist

- Do **not** say you used the OpenAI / Claude / Gemini API.
- Do **not** say you used hosted embeddings.
- Do **not** claim the demo video link exists before you upload it.
- Do **not** claim the system can answer about every Wikipedia page — only the ingested entities work.
- Do **not** mention private credentials, env files, or proxies.

## Final upload / submission checklist

- [ ] Push the latest code to a public GitHub repo.
- [ ] Upload the recording to Loom (unlisted) or YouTube (unlisted).
- [ ] Replace `Demo video: TODO` in `README.md` with the real link.
- [ ] Verify every README command works on a clean shell.
- [ ] Verify the demo video link opens in an incognito browser.
- [ ] Submit the GitHub repo link.
- [ ] Submit the demo video link if your course requires it as a separate submission.
