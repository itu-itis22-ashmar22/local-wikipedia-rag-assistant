# Local Wikipedia RAG Assistant

A localhost ChatGPT-style assistant that answers questions about famous people and famous places using **only locally ingested Wikipedia data, local embeddings, a local Chroma vector store, and a local Ollama language model**. No external LLM or embedding API is used.

This project is the BLG483E HW3 — Project 3 submission.

---

## Project goal

Build a simplified retrieval-augmented generation (RAG) system that:

1. Ingests Wikipedia pages for at least 20 famous people and 20 famous places.
2. Chunks the article text.
3. Generates embeddings locally and stores them in a vector database.
4. Classifies every user query as person / place / both / unknown.
5. Retrieves the most relevant chunks via metadata filtering on Chroma.
6. Generates a grounded answer with a local Ollama model.
7. Exposes everything through a simple Streamlit chat UI.

The project follows the assignment's instruction to use language-native functionality (`requests`, `BeautifulSoup`, plain Python) instead of fully featured libraries that hide the core RAG work (no LangChain, no LlamaIndex).

---

## Assignment alignment

| Requirement | Where it is satisfied |
| --- | --- |
| Ingest Wikipedia pages locally | `scripts/ingest_wikipedia.py`, `src/wiki_ingestor.py` |
| 20+ people, 20+ places (incl. required minimum set) | `src/entities.py` |
| Chunk large documents | `scripts/build_chunks.py`, `src/chunker.py` |
| Local embeddings | `src/embeddings.py` (Ollama `nomic-embed-text`) |
| Vector store | `src/vector_store.py` (Chroma, single collection + metadata = Option B) |
| Retrieve with person / place / both routing | `src/query_classifier.py`, `src/retriever.py` |
| Local generation, grounded, "I don't know" fallback | `src/generator.py`, `src/rag_pipeline.py` |
| Chat UI with clear and view-context controls | `app.py` (Streamlit) |
| Localhost only, no external LLM API | Whole project — `requirements.txt` only contains local-friendly deps |

---

## Tech stack

- Python 3.10+
- [Streamlit](https://streamlit.io/) — chat UI
- [Ollama](https://ollama.com/) — local LLM runtime
  - `llama3.2:3b` for generation
  - `nomic-embed-text` for embeddings
- [Chroma](https://www.trychroma.com/) — persistent local vector store
- [BeautifulSoup4](https://www.crummy.com/software/BeautifulSoup/) and `requests` — Wikipedia ingestion

---

## Folder structure

```
local Wikipedia RAG assistant/
├── README.md                     <- this file
├── Product_prd.md                <- product requirements document
├── recommendation.md             <- production deployment recommendations
├── requirements.txt              <- Python dependencies
├── .gitignore
│
├── app.py                        <- Streamlit chat UI
├── config.py                     <- paths, model names, chunk size, top_k
│
├── data/
│   ├── raw/people/               <- one JSON per ingested person
│   ├── raw/places/               <- one JSON per ingested place
│   ├── processed/chunks.jsonl    <- one chunk per line, with metadata
│   └── chroma/                   <- persistent Chroma vector store
│
├── scripts/
│   ├── ingest_wikipedia.py       <- step 1: download Wikipedia data
│   ├── build_chunks.py           <- step 2: chunk articles
│   ├── build_vector_store.py     <- step 3: embed + store in Chroma
│   ├── reset_data.py             <- wipe processed / chroma / all
│   ├── test_retrieval.py         <- smoke test (no LLM)
│   └── test_rag.py               <- end-to-end smoke test
│
├── src/
│   ├── entities.py               <- 20 people + 20 places
│   ├── wiki_ingestor.py          <- Wikipedia HTTP + HTML cleaning
│   ├── chunker.py                <- character chunking with overlap
│   ├── embeddings.py             <- Ollama embeddings wrapper
│   ├── vector_store.py           <- Chroma client + query helpers
│   ├── query_classifier.py       <- rule-based classifier
│   ├── retriever.py              <- classifier + Chroma search + formatting
│   ├── generator.py              <- Ollama generate + grounded prompt
│   └── rag_pipeline.py           <- single entry point used by CLI + UI
│
└── docs/
    ├── architecture.md
    ├── demo_script.md
    └── pdf_requirement_checklist.md
```

---

## Setup instructions

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
```

macOS / Linux:

```bash
source .venv/bin/activate
```

Windows:

```bat
.venv\Scripts\activate
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Install Ollama and pull the local models

Install Ollama from <https://ollama.com/>. Then start the daemon and pull the two models:

```bash
ollama serve   # leave running in its own terminal
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

Verify the models are available:

```bash
ollama list
```

---

## Data pipeline (run once, in order)

```bash
python scripts/ingest_wikipedia.py
python scripts/build_chunks.py
python scripts/build_vector_store.py
```

What each step does:

1. `ingest_wikipedia.py` — downloads every Wikipedia page in `src/entities.py` and writes one cleaned JSON file per entity into `data/raw/people/` or `data/raw/places/`. Existing files are skipped unless you pass `--force`.
2. `build_chunks.py` — reads every raw JSON, normalizes the text, and writes overlapping chunks to `data/processed/chunks.jsonl`. Each line carries metadata (`type`, `entity`, `source_url`, `title`, `chunk_index`).
3. `build_vector_store.py` — embeds every chunk locally via Ollama and writes them into the Chroma collection `wikipedia_rag_chunks` under `data/chroma/`.

Optional reset commands:

```bash
python scripts/reset_data.py --chroma       # drop just the vector DB
python scripts/reset_data.py --processed    # drop chunks.jsonl
python scripts/reset_data.py --all          # drop everything (incl. raw)
```

---

## Test commands

```bash
python scripts/test_retrieval.py   # classify + Chroma search, no LLM
python scripts/test_rag.py         # full end-to-end pipeline
```

`test_retrieval.py` is the fastest way to verify ingestion + chunking + embeddings without spinning up the generation model.

---

## Run the chat app

```bash
streamlit run app.py
```

Streamlit will print a `http://localhost:8501` URL. Open it in any browser.

The UI lets you:

- ask questions in a chat-style input;
- read grounded answers;
- expand the **Sources used** panel to see which entities and chunks were retrieved;
- toggle **Show retrieved context** in the sidebar to inspect the exact text the model saw;
- press **Clear chat** to reset the conversation.

---

## Example queries

People:

- Who was Albert Einstein and what is he known for?
- What did Marie Curie discover?
- Why is Nikola Tesla famous?
- Compare Lionel Messi and Cristiano Ronaldo.
- What is Frida Kahlo known for?

Places:

- Where is the Eiffel Tower located?
- Why is the Great Wall of China important?
- What is Machu Picchu?
- What was the Colosseum used for?
- Where is Mount Everest?

Mixed:

- Which famous place is located in Turkey?
- Which person is associated with electricity?
- Compare Albert Einstein and Nikola Tesla.
- Compare the Eiffel Tower and the Statue of Liberty.

Failure cases (the model should reply with "I don't know based on the local Wikipedia data."):

- Who is the president of Mars?
- Tell me about a random unknown person John Doe.

---

## Design decisions

- **One Chroma collection with metadata (Option B)** instead of two separate stores. Routing is done by writing `where={"type": "person"}` (or `"place"`) at query time. This keeps the embedding pipeline, the persistence layer, and the query path identical for every entity and makes mixed/comparison queries trivial — drop the filter and search the whole corpus.
- **Rule-based query classifier** (entity-name match → person/place keyword hints → unknown). The assignment explicitly allows simple keyword/rule-based logic; using an LLM here would be slower and harder to demo.
- **Local Ollama with `llama3.2:3b`** as the default generation model — it is small enough to run on a normal laptop, large enough to follow grounded-prompt instructions, and runs fully offline.
- **`nomic-embed-text` via Ollama** for embeddings — keeps the entire RAG loop local and avoids `sentence-transformers` weights downloads at runtime.
- **Character-based chunking with overlap** (1200 / 200) — easy to reason about, no tokenizer dependency, and keeps boundary information available to the embedder.
- **Streamlit** UI — minimal, single-file, runs fully on localhost, no auth or session state to set up.

---

## Limitations

- Answer quality is bounded by the quality of the Wikipedia text and the small local model.
- A 3B-parameter local model is slower than hosted models and occasionally over-summarizes.
- Rule-based query classification is intentionally simple — it does not understand pronouns, negation, or unusual phrasings.
- Retrieval is dense top-k only; there is no reranking or hybrid search.
- The system can only answer about the entities listed in `src/entities.py`. Unknown people or unknown places are intentionally answered with the fixed "I don't know" string.

---

## Grading alignment

| Section of the rubric | Files |
| --- | --- |
| Ingest | `scripts/ingest_wikipedia.py`, `src/wiki_ingestor.py`, `src/entities.py` |
| Chunk | `scripts/build_chunks.py`, `src/chunker.py` |
| Embed / Store | `scripts/build_vector_store.py`, `src/embeddings.py`, `src/vector_store.py` |
| Retrieve | `src/query_classifier.py`, `src/retriever.py`, `scripts/test_retrieval.py` |
| Generate | `src/generator.py`, `src/rag_pipeline.py`, `scripts/test_rag.py` |
| Chat interface | `app.py` |
| Documentation | `README.md`, `Product_prd.md`, `recommendation.md`, `docs/architecture.md`, `docs/demo_script.md`, `docs/pdf_requirement_checklist.md` |
| Demo video | See link below |

---

## Demo video

Demo video: [(https://www.youtube.com/watch?v=NaWpFjD100A)]
