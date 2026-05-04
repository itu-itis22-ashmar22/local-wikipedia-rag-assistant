# Production deployment recommendation

This document describes how the Local Wikipedia RAG Assistant would change if it had to leave the laptop and become a real production service. The current submission is intentionally localhost-only because that is what the assignment requires.

## What would change in production

- The tightly coupled "ingest → chunk → embed → store → query" pipeline would be split into independent jobs orchestrated by something like Airflow, Prefect, or a simple cron + queue setup.
- Every layer (ingestion, embedding, vector DB, generation) would become independently deployable services with health checks and SLOs.
- A small API service (FastAPI) would expose `/query`, `/healthz`, and `/sources/{id}` endpoints; the Streamlit demo UI would either remain as a thin client or be replaced with a production frontend.
- The single in-process Chroma `PersistentClient` would be replaced with a server-mode vector database accessible over the network.
- Authentication, rate-limiting, audit logging, and per-user usage tracking would be added.

## Deployment considerations

- Containerize each component (ingestor, embedder, vector DB, API, UI) with Docker and ship via Docker Compose, Kubernetes, or a managed PaaS.
- Run Ollama on a GPU-backed node when latency matters; otherwise run a hosted LLM behind an interface compatible with the same prompt template.
- Use a dedicated object store (S3, GCS, MinIO) for the raw JSON and chunks.jsonl artifacts so multiple replicas of the embedder can share the same source of truth.
- Store secrets (model registry tokens, DB credentials) in a secret manager — never in `.env` files.

## Model considerations

- Move from `llama3.2:3b` to a larger local model (e.g. `llama3.1:8b`, `mistral`, or `phi3:medium`) when GPU is available, or to a hosted model behind a privacy review.
- Add streaming token output via `ollama.generate(..., stream=True)` so the user sees the answer immediately.
- Consider distinct embedding models for short queries vs. long passages, or fine-tune `nomic-embed-text` on biographical / geographical text for a small retrieval gain.
- Re-evaluate the prompt template regularly — small models drift more on grounded-answer instructions than larger ones.

## Vector database considerations

- Replace local Chroma with a server (Chroma server mode, Qdrant, Weaviate, pgvector). All of those support metadata filters with the same semantics we use here.
- Add a hybrid retrieval pipeline (BM25 + dense) and a cross-encoder reranker before the LLM.
- Add nightly re-embedding when the underlying model is upgraded.

## Monitoring and logging

- Log every query with: query text, classification, filter, retrieved chunk IDs, distances, latency for embed/search/generate, model name, prompt token count, response token count.
- Track answer rate vs. "I don't know" rate per entity to flag missing or low-quality articles.
- Capture user feedback (thumbs up/down) and connect it to the chunk IDs used so we can prioritize improvements.
- Alert on Ollama unreachable, Chroma latency, embedding failures, abnormal "I don't know" spikes.

## Security and privacy

- Localhost mode already keeps all queries on-device; production mode must explicitly state where data lives.
- Add per-user data isolation if the corpus ever becomes user-specific.
- Sanitize user queries before logging (PII redaction).
- Rotate Ollama / DB credentials on a schedule.
- Add CSP, HTTPS termination, and standard webapp hardening for the Streamlit (or replacement) UI.

## Caching

- Add an in-memory or Redis-backed query cache keyed on `(query, top_k, filter)` for repeated questions.
- Cache embeddings of frequently-asked questions to skip embedding work entirely.
- Cache final answers for 5–15 minutes for popular questions, with explicit invalidation when the underlying chunks change.

## Citation highlighting

- Return character offsets along with each chunk so the UI can highlight the exact passage cited by the answer.
- Show a confidence indicator based on max-similarity score and number of supporting chunks.

## Better entity classification

- Replace the rule-based classifier with a small transformer classifier trained on labeled queries.
- Add an "intent" axis (definition, comparison, location, date, controversy) on top of the type axis.
- Detect compound entities ("Eiffel Tower vs. Statue of Liberty") via dependency parsing and route them to a structured comparison prompt.

## Data refresh

- Keep a Wikipedia revision id per entity and re-fetch only when revisions change.
- Run a nightly job that re-ingests, re-chunks, and re-embeds modified pages.
- Version the embedding model; when it changes, re-embed the full corpus and write to a new collection so traffic can be cut over atomically.

## Limitations of the current design

- Single Chroma file means a single writer; concurrent ingestion is not safe.
- Query classifier cannot tell "Albert" (the prince) from "Albert Einstein" without an exact full-name match.
- 3B-parameter local model occasionally summarizes too aggressively or invents transitions; a larger model removes most of this.
- No evaluation harness — answer quality is tracked only manually.

## Future improvements

- Streaming responses in the Streamlit UI.
- Source highlighting that points at the exact sentence used.
- Persistent chat history with named conversations.
- Pluggable model adapter (Ollama, OpenAI-compatible, vLLM) selected at runtime.
- Automatic evaluation (RAGAS-style) so we can compare model + chunking changes objectively.
- Scheduled Wikipedia refresh job and a small UI to add new entities.
