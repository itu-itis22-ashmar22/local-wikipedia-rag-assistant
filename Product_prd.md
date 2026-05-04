# Product Requirements Document — Local Wikipedia RAG Assistant

## Product name

Local Wikipedia RAG Assistant.

## Problem statement

Students and curious users want a ChatGPT-style chat experience that answers questions about famous people and famous places without sending any data off their machine and without paying for a hosted LLM. Most existing assistants either hallucinate freely on small biographical questions or require an internet API.

We want a localhost-only system that ingests a fixed set of Wikipedia pages, retrieves the relevant chunks, and uses a small local language model to compose a grounded answer.

## Target users

- The course instructor evaluating BLG483E HW3 Project 3.
- Students who want a reference RAG implementation that does not hide the core retrieval logic behind a framework.
- Anyone who wants to ask questions about a known fixed corpus while staying offline.

## Product goal

Provide a chat-style local app that, for the assignment's required entities (and any added by the user), answers questions by retrieving local Wikipedia chunks and prompting a local Ollama model — and that clearly says "I don't know based on the local Wikipedia data." when the corpus does not support an answer.

## Core user flow

1. The user runs `streamlit run app.py` after a one-time data pipeline.
2. The user types a question in the chat input.
3. The system:
   - classifies the query (person / place / both / unknown),
   - retrieves the top-k chunks from Chroma using a metadata filter,
   - asks the local LLM to answer using only that context,
   - shows the answer plus the sources.
4. The user can optionally tick "Show retrieved context" to see the exact chunk text and can clear the chat at any time.

## Functional requirements

- Ingest at least 20 famous people and 20 famous places, including the required minimum set defined by the assignment.
- Store every ingested article locally as JSON.
- Chunk every article with a configurable size and overlap.
- Generate embeddings locally with Ollama (`nomic-embed-text`).
- Persist embeddings and metadata in a single Chroma collection.
- Classify every query into person / place / both / unknown using rule-based logic.
- Apply a Chroma `where` filter based on the classification (no filter for both/unknown).
- Compose a grounded prompt that forces the model to answer only from the retrieved context.
- Use `llama3.2:3b` via Ollama as the default generation model.
- Reply with the exact string `I don't know based on the local Wikipedia data.` when the context cannot support an answer.
- Provide a Streamlit chat UI that can ask, answer, optionally show context, and clear the chat.
- Provide CLI scripts that mirror every pipeline step for transparency.

## Non-functional requirements

- Localhost only — no outbound calls except to Wikipedia during ingestion.
- No external LLM or hosted embedding API.
- Reproducible: the instructor can run the project from a fresh clone using only the README.
- Readable code that does not hide the core RAG logic behind a framework.
- Friendly error messages when Ollama is missing, models are missing, or the vector store has not been built.

## Out-of-scope items

- User authentication or multi-user support.
- Internet-search fallback when Chroma cannot answer.
- Voice input / TTS.
- Persistent chat history across sessions.
- Real-time updates to Wikipedia data.

## Data requirements

- Each entity is stored as `data/raw/{people|places}/<slug>.json` with `entity`, `type`, `url`, `title`, `text`.
- Chunks live in `data/processed/chunks.jsonl`, one JSON object per line, carrying `chunk_id`, `entity`, `type`, `source_url`, `title`, `chunk_index`, and `text`.
- Embeddings live in `data/chroma/` under collection `wikipedia_rag_chunks` with the same metadata fields.

## RAG pipeline design

1. Ingestion — Wikipedia HTML → BeautifulSoup → cleaned plain text JSON.
2. Chunking — character-based fixed size (1200) with overlap (200).
3. Embedding — local Ollama `nomic-embed-text`.
4. Storage — Chroma persistent client, one collection, metadata = type/entity/url/title/chunk_index.
5. Retrieval — rule-based classifier → metadata filter → top-k Chroma search.
6. Generation — `llama3.2:3b` prompted with a strict grounded-prompt template.
7. Display — Streamlit chat with sources panel and optional context expander.

## Retrieval behavior

- `query_type == "person"` → `where={"type": "person"}`.
- `query_type == "place"` → `where={"type": "place"}`.
- `query_type in {"both", "unknown"}` → no filter, search the whole corpus.
- Top-k = 5.

## Generation behavior

- The model is told it MUST answer only from the retrieved context.
- The model is told to refuse outside knowledge and to use the exact "I don't know" string when context is insufficient.
- Temperature is set to 0.2 to discourage hallucination.

## Failure behavior

- Empty / non-existent / unknown entities → "I don't know based on the local Wikipedia data."
- Ollama not running → user-visible error with the exact `ollama serve` instruction.
- Missing model → user-visible error with the exact `ollama pull <model>` instruction.
- Missing Chroma collection → user-visible error pointing the user at `python scripts/build_vector_store.py`.

## UI requirements

- Streamlit page titled "Local Wikipedia RAG Assistant".
- Sidebar showing the local stack, a "Show retrieved context" checkbox, and a "Clear chat" button.
- Example questions block visible before the first message.
- Chat history kept in `st.session_state["messages"]` only.
- Each assistant response shows: classification reason, sources expander, optional context expander.

## Success criteria

- The instructor can run the project end-to-end with only the README.
- The system answers all assignment example questions correctly when the data is present.
- Failure cases produce the exact "I don't know" string.
- No external LLM or embedding API call is ever made.

## Demo requirements

- 5-minute Loom or unlisted YouTube video.
- Covers: system overview, live ingestion, vector store creation, live question answering, failure case, technical decisions, tradeoffs, and improvements.
- The README contains a "Demo video" placeholder that must be replaced with the actual link before submission.
