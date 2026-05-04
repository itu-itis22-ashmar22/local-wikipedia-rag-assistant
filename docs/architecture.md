# Architecture

## Overview

The Local Wikipedia RAG Assistant is a localhost retrieval-augmented generation system. It answers questions about famous people and famous places using locally ingested Wikipedia data, local embeddings, a local Chroma vector database, and a local Ollama language model.

The high-level pipeline is:

```text
Wikipedia
   │
   │ ingestion with requests + BeautifulSoup
   ▼
data/raw/people/ and data/raw/places/
   │
   │ chunking with src/chunker.py
   ▼
data/processed/chunks.jsonl
   │
   │ local embeddings with Ollama nomic-embed-text
   ▼
data/chroma/
   │
   │ Chroma collection: wikipedia_rag_chunks
   ▼
query classification + retrieval
   │
   │ exact entity filter / type filter / comparison overview chunks
   ▼
grounded prompt + retrieved context
   │
   │ local generation with Ollama llama3.2:3b
   ▼
answer + sources
   │
   │ Streamlit chat UI
   ▼
user

The system runs fully on localhost after ingestion. Wikipedia is the only external destination, and it is used only during the ingestion step.

Data ingestion flow

scripts/ingest_wikipedia.py iterates over REQUIRED_PEOPLE and REQUIRED_PLACES from src/entities.py.

For each entity, it calls fetch_wikipedia_page in src/wiki_ingestor.py.

The ingestion flow is:

Build the Wikipedia URL from the entity name.
Fetch the page using requests.
Parse the HTML using BeautifulSoup.
Remove unnecessary page elements such as scripts, styles, tables, navigation boxes, references, and footer-like sections.
Extract clean article text.
Save the result as JSON into one of these folders:
data/raw/people/
data/raw/places/

Each saved JSON file contains:

{
  "entity": "Albert Einstein",
  "type": "person",
  "url": "https://en.wikipedia.org/wiki/Albert_Einstein",
  "title": "Albert Einstein",
  "text": "..."
}

Existing raw files are skipped unless --force is passed.

Example command:

python scripts/ingest_wikipedia.py

Forced re-ingestion:

python scripts/ingest_wikipedia.py --force
Entity set

The system ingests at least:

20 famous people
20 famous places

The required assignment entities are stored in src/entities.py.

Examples of required people include:

Albert Einstein
Marie Curie
Leonardo da Vinci
William Shakespeare
Ada Lovelace
Nikola Tesla
Lionel Messi
Cristiano Ronaldo
Taylor Swift
Frida Kahlo

Examples of required places include:

Eiffel Tower
Great Wall of China
Taj Mahal
Grand Canyon
Machu Picchu
Colosseum
Hagia Sophia
Statue of Liberty
Pyramids of Giza
Mount Everest

Additional entities are included so the system reaches the 20 people / 20 places minimum.

Chunking flow

scripts/build_chunks.py calls the chunking logic in src/chunker.py.

The chunking flow is:

Load all raw JSON files from:
data/raw/people/
data/raw/places/
Normalize whitespace.
Split long article text into smaller overlapping chunks.
Save all chunks into:
data/processed/chunks.jsonl

The project uses:

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200

Each chunk is written as one JSON object per line.

Example chunk:

{
  "chunk_id": "person_albert_einstein_0000",
  "entity": "Albert Einstein",
  "type": "person",
  "source_url": "https://en.wikipedia.org/wiki/Albert_Einstein",
  "title": "Albert Einstein",
  "chunk_index": 0,
  "text": "Albert Einstein ..."
}

Character-based chunking was chosen because it is simple, transparent, and easy to explain in a short demo. The overlap helps preserve context between adjacent chunks.

Example command:

python scripts/build_chunks.py
Embedding flow

src/embeddings.py creates local embeddings through Ollama.

The embedding model is:

nomic-embed-text

The function get_embedding(text) calls Ollama locally and returns the embedding vector.

The project does not use external embedding APIs.

Example local model command:

ollama pull nomic-embed-text

The embedding step is intentionally simple. Batch embedding is implemented as a normal Python loop so the process remains inspectable and easy to debug.

Vector storage flow

src/vector_store.py opens a persistent Chroma client at:

data/chroma/

The Chroma collection name is:

wikipedia_rag_chunks

Each chunk is stored with:

id
document text
embedding vector
metadata

Metadata includes:

{
  "entity": "Albert Einstein",
  "type": "person",
  "source_url": "https://en.wikipedia.org/wiki/Albert_Einstein",
  "title": "Albert Einstein",
  "chunk_index": 0
}

The vector store can be rebuilt with:

python scripts/build_vector_store.py

By default, the build script resets the collection before rebuilding it. This makes the pipeline repeatable and easier to test.

Why one Chroma collection with metadata?

The project uses one Chroma collection with metadata, which corresponds to Option B from the assignment.

This design was chosen because:

Every chunk can be stored in one shared vector store.
Exact entity questions can filter directly by entity name.
Person/place questions can fall back to type filtering.
Mixed and comparison questions can retrieve from multiple entities without needing multiple databases.
Adding future entity types would only require adding another metadata value.
The architecture stays simple: one persistence folder, one collection, and one query path.

Examples of metadata filters:

{"entity": "Eiffel Tower"}
{"type": "person"}
{"type": "place"}
Query classification flow

src/query_classifier.py classifies every user query as one of:

person
place
both
unknown

The classifier is rule-based.

It works in this order:

Check whether the query contains an exact known person name.
Check whether the query contains an exact known place name.
If both person and place entities are found, classify as both.
If only people are found, classify as person.
If only places are found, classify as place.
If no exact entity name is found, use keyword hints.
If no signal is found, classify as unknown.

The classifier also returns:

matched people
matched places
reason for classification

Example output:

{
  "query_type": "place",
  "matched_people": [],
  "matched_places": ["Eiffel Tower"],
  "reason": "Query mentions known place(s): Eiffel Tower."
}

This makes the demo easier because the UI can show why the system routed the query in a certain way.

Retrieval flow

src/retriever.py connects classification with Chroma retrieval.

The retrieval behavior is:

Classify the query using src/query_classifier.py.
If the query mentions exact entities, retrieve only from those entities using metadata filtering.
If the query is a comparison question with multiple matched entities, load each entity's overview chunk, usually chunk_index = 0, from chunks.jsonl.
If the query does not mention an exact entity, use small rule-based hints for assignment-style questions.
If no exact entity or special hint applies, fall back to broad metadata filtering by type.
Normalize the retrieved results into a clean list of dictionaries.
Format those retrieved chunks as [Source N] blocks for the local LLM prompt.

Exact entity filtering prevents unrelated chunks from entering the prompt.

Example:

Where is the Eiffel Tower located?

The classifier detects Eiffel Tower, so retrieval filters by:

{"entity": "Eiffel Tower"}

For assignment-style questions that do not include the exact entity name, the retriever uses small hints:

Turkey or Istanbul → Hagia Sophia
electricity or electrical → Nikola Tesla

For comparison questions, the retriever uses overview chunks.

Example:

Compare the Eiffel Tower and the Statue of Liberty.

The retriever loads:

Eiffel Tower chunk 0
Statue of Liberty chunk 0

This avoids random deep chunks and gives the local model cleaner context.

Answer generation flow

src/generator.py builds a strict grounded prompt for the local model.

The prompt instructs the model to:

answer only using retrieved local Wikipedia context;
not use outside knowledge;
not invent dates, measurements, locations, rankings, awards, or relationships;
return exactly I don't know based on the local Wikipedia data. if the context does not support the answer;
keep answers short and direct.

The generation model is:

llama3.2:3b

The generation call uses Ollama locally:

ollama.generate(
    model="llama3.2:3b",
    prompt=prompt,
    options={
        "temperature": 0.0,
        "top_p": 0.2,
        "num_predict": 120,
    },
)

After generation, answers are limited to at most three sentences. This keeps the demo concise and reduces the chance of unsupported extra details.

src/rag_pipeline.py connects retrieval and generation through:

answer_question(query, show_context=False)

This function is used by both the test scripts and the Streamlit UI.

Streamlit UI flow

app.py provides the chat interface.

The UI allows the user to:

ask questions;
receive answers;
see the query classification;
see the source chunks used;
optionally view the retrieved context;
clear the chat history.

The sidebar shows:

local generation model;
embedding model;
vector store;
local data source;
retrieved-context toggle;
clear-chat button.

The Streamlit app runs on:

http://localhost:8501

Example command:

streamlit run app.py

or from the virtual environment:

.venv/bin/streamlit run app.py
Localhost-only constraint

The project is designed to run locally.

Local components:

Streamlit UI runs locally.
Chroma vector database is stored locally.
Ollama generation runs locally.
Ollama embeddings run locally.
Raw Wikipedia data is saved locally after ingestion.

The only external network call is during ingestion, when the project downloads pages from Wikipedia. After ingestion and vector store creation, the question-answering system uses local data and local models.

No external LLM API is used.

The project does not use:

OpenAI API
Claude API
Gemini API
Cohere API
hosted embedding APIs
LangChain
LlamaIndex
How hallucination is reduced

The project reduces hallucination using several layers:

Local retrieved context only
The model receives retrieved Wikipedia chunks and is instructed to answer only from those chunks.

Strict fallback string
If the answer is not supported, the model should return:

I don't know based on the local Wikipedia data.

Low randomness
Generation uses:

temperature = 0.0
top_p = 0.2
Short answers
Answers are limited to at most three sentences.
Exact entity filtering
If the query mentions an entity like Eiffel Tower, the retriever filters directly to that entity instead of searching all places.
Overview chunks for comparison questions
Comparison questions use chunk 0 from each matched entity, which usually contains the clean article introduction.
Visible sources
The UI shows the sources used, so the user can inspect which chunks supported the answer.
Test flow

The project includes two main test scripts.

Retrieval test
python scripts/test_retrieval.py

This checks:

query classification;
metadata filters;
retrieved entities;
retrieved chunk previews.

It does not call the local LLM.

End-to-end RAG test
python scripts/test_rag.py

This checks:

classification;
retrieval;
local generation;
sources;
grounded fallback behavior.

Important tested examples include:

Who was Albert Einstein and what is he known for?
Where is the Eiffel Tower located?
Which famous place is located in Turkey?
Which person is associated with electricity?
Compare the Eiffel Tower and the Statue of Liberty.
Who is the president of Mars?
Example successful behaviors
Exact person query

Query:

Who was Albert Einstein and what is he known for?

Behavior:

classification = person
retrieval = Albert Einstein chunks
generation = grounded answer about Einstein
Exact place query

Query:

Where is the Eiffel Tower located?

Behavior:

classification = place
retrieval = Eiffel Tower chunks
generation = answer from Eiffel Tower context
Hint-based mixed query

Query:

Which famous place is located in Turkey?

Behavior:

classification = place
retrieval hint = Hagia Sophia
generation = answer from Hagia Sophia context
Failure case

Query:

Who is the president of Mars?

Behavior:

classification = person
retrieval may return weak unrelated person chunks
generation = I don't know based on the local Wikipedia data.

This demonstrates the strict fallback behavior when the corpus does not support the answer.

Tradeoffs

The project is intentionally simple and explainable.

Main tradeoffs:

The local model is smaller than hosted LLMs, so answer wording may occasionally be imperfect.
Rule-based classification is easy to explain but less flexible than an LLM-based classifier.
Dense vector retrieval is used without a reranker.
The system only answers about ingested entities.
Wikipedia quality affects final answer quality.
The pipeline prioritizes transparency over maximum performance.
Possible improvements

Future improvements could include:

hybrid keyword + vector retrieval;
reranking retrieved chunks;
better entity alias support;
improved unknown-question detection;
caching frequent answers;
streaming responses;
stronger citation highlighting;
latency measurement;
comparing different local models;
supporting more entity types such as organizations or events.
