# PDF requirement checklist

This file maps each requirement from the assignment PDF to the files that satisfy it. The PDF is the only source of truth.

## 1. Ingest

| PDF requirement | Implemented? | Files |
| --- | --- | --- |
| Collect data from Wikipedia pages | Yes | `src/wiki_ingestor.py`, `scripts/ingest_wikipedia.py` |
| Store data locally | Yes | `data/raw/people/*.json`, `data/raw/places/*.json` |
| At least 20 famous people | Yes — 20 names | `src/entities.py::REQUIRED_PEOPLE` |
| At least 20 famous places | Yes — 20 names | `src/entities.py::REQUIRED_PLACES` |
| Required minimum people set | Yes | first 10 entries of `REQUIRED_PEOPLE` |
| Required minimum places set | Yes | first 10 entries of `REQUIRED_PLACES` |

## 2. Chunk

| PDF requirement | Implemented? | Files |
| --- | --- | --- |
| Split documents into smaller chunks | Yes | `src/chunker.py::split_text_into_chunks` |
| Defined chunk size and strategy | Yes — 1200 chars + 200 overlap | `config.py::CHUNK_SIZE`, `CHUNK_OVERLAP` |
| Designed for large documents | Yes — character-based, streamed line-by-line | `src/chunker.py` |
| Strategy explained | Yes | `README.md`, `docs/architecture.md` |

## 3. Embed and Store

| PDF requirement | Implemented? | Files |
| --- | --- | --- |
| Generate embeddings locally | Yes — Ollama `nomic-embed-text` | `src/embeddings.py` |
| No external embedding API | Yes — only `ollama` is imported | `src/embeddings.py`, `requirements.txt` |
| Use a local embedding model | Yes | `config.py::EMBEDDING_MODEL` |
| Store in a vector database | Yes — Chroma persistent client | `src/vector_store.py` |
| Option A or B selected and explained | Option B — one collection + metadata | `README.md`, `docs/architecture.md` |
| Metadata includes type / entity / source_url / title / chunk_index | Yes | `src/vector_store.py::build_vector_store` |

## 4. Retrieve

| PDF requirement | Implemented? | Files |
| --- | --- | --- |
| Retrieve relevant chunks | Yes | `src/vector_store.py::query_vector_store`, `src/retriever.py::retrieve_context` |
| Person / place / both routing | Yes | `src/query_classifier.py`, `src/retriever.py::build_metadata_filter` |
| Rule-based logic acceptable | Yes — explicit rules | `src/query_classifier.py` |
| Smoke test for retrieval | Yes | `scripts/test_retrieval.py` |

## 5. Generate

| PDF requirement | Implemented? | Files |
| --- | --- | --- |
| Use a local language model | Yes — Ollama `llama3.2:3b` | `src/generator.py` |
| No external LLM API | Yes — only `ollama` is imported | `src/generator.py`, `requirements.txt` |
| Grounded in retrieved context | Yes — strict prompt template | `src/generator.py::build_grounded_prompt` |
| "I don't know" fallback | Yes — exact string `I don't know based on the local Wikipedia data.` | `src/generator.py::NOT_KNOWN_ANSWER`, `src/rag_pipeline.py` |
| End-to-end smoke test | Yes | `scripts/test_rag.py` |

## 6. Chat interface

| PDF requirement | Implemented? | Files |
| --- | --- | --- |
| Simple chat UI | Yes — Streamlit | `app.py` |
| Ask questions / receive answers | Yes — `st.chat_input` + `st.chat_message` | `app.py` |
| Optionally view retrieved context | Yes — sidebar checkbox | `app.py` |
| Clear / reset chat | Yes — sidebar button | `app.py` |

## 7. Technical constraints

| PDF requirement | Implemented? | Where |
| --- | --- | --- |
| Runs fully on localhost | Yes | whole project |
| Python | Yes | `*.py` |
| Ollama for the local model | Yes | `src/embeddings.py`, `src/generator.py` |
| Chroma vector store | Yes | `src/vector_store.py` |
| Streamlit or CLI UI | Yes — Streamlit | `app.py` |
| No external LLM API | Yes | `requirements.txt` only contains local-friendly deps |

## 8. Demo requirement

| PDF requirement | Implemented? | Where |
| --- | --- | --- |
| 5-minute Loom or unlisted YouTube video | Pending — record and link before submission | `README.md::Demo video` |
| System overview | Yes — script provided | `docs/demo_script.md` |
| Live ingestion + question answering | Yes — script provided | `docs/demo_script.md` |
| Technical decisions / model choice / retrieval method | Yes — script provided | `docs/demo_script.md` |
| Tradeoffs and limitations | Yes — script provided | `docs/demo_script.md` |
| Possible improvements | Yes — script provided | `docs/demo_script.md` |

## 9. Code submission

| PDF requirement | Implemented? | Files |
| --- | --- | --- |
| Public GitHub repository | Pending — push before submission | n/a |
| Working source code | Yes | full repo |
| Clear instructions to run | Yes | `README.md` |
| Requirements file | Yes | `requirements.txt` |
| Ingestion scripts | Yes | `scripts/ingest_wikipedia.py` |
| Vector store creation logic | Yes | `scripts/build_vector_store.py` + `src/vector_store.py` |
| Chat interface implementation | Yes | `app.py` |
| `README.md` | Yes | `README.md` |
| `Product_prd.md` | Yes | `Product_prd.md` |
| `recommendation.md` | Yes | `recommendation.md` |

## 10. README explanation

| PDF requirement | Implemented? |
| --- | --- |
| Install dependencies | Yes |
| Run the local model | Yes (Ollama install + pull) |
| Ingest data | Yes |
| Start the application | Yes |
| Example queries | Yes |

## Remaining manual steps before submission

- Record the 5-minute demo video and replace the `Demo video: TODO` line in `README.md`.
- Push the repository to public GitHub.
- (Optional) decide whether to commit `data/raw/` and `data/processed/`. The default `.gitignore` excludes them so the instructor regenerates the data via the README commands.
