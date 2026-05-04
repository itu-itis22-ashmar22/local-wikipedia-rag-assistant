"""
Streamlit chat UI for the Local Wikipedia RAG Assistant.

Run from the project root:

    streamlit run app.py

The UI is intentionally minimal:
* sidebar shows the local stack and contains the "show retrieved context"
  checkbox and the "clear chat" button;
* a chat-style main area renders the conversation;
* every assistant turn lists the entities used as sources, and (if the
  checkbox is on) the full retrieved context.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import config  # noqa: E402
from src.rag_pipeline import answer_question  # noqa: E402


# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Local Wikipedia RAG Assistant",
    page_icon=":books:",
    layout="wide",
)

st.title("Local Wikipedia RAG Assistant")
st.caption(
    "A localhost ChatGPT-style assistant for famous people and famous places."
)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Project")
    st.write("Local Wikipedia RAG Assistant")
    st.write("BLG483E HW3 — Project 3")

    st.header("Local stack")
    st.write(f"Generation model: `{config.GENERATION_MODEL}`")
    st.write(f"Embedding model: `{config.EMBEDDING_MODEL}`")
    st.write("Vector store: `Chroma`")
    st.write("Data source: local Wikipedia files")

    st.header("Options")
    show_context = st.checkbox("Show retrieved context", value=False)

    if st.button("Clear chat", type="secondary"):
        st.session_state["messages"] = []
        st.rerun()

    st.caption(
        "This system answers only from the locally ingested Wikipedia data. "
        "No external LLM or embedding API is used."
    )


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state["messages"] = []


# ---------------------------------------------------------------------------
# Example questions (only shown before the first message)
# ---------------------------------------------------------------------------
if not st.session_state["messages"]:
    st.subheader("Example questions")
    col_p, col_pl, col_f = st.columns(3)
    with col_p:
        st.markdown("**People**")
        st.markdown(
            "- Who was Albert Einstein and what is he known for?\n"
            "- What did Marie Curie discover?\n"
            "- Why is Nikola Tesla famous?\n"
            "- Compare Lionel Messi and Cristiano Ronaldo."
        )
    with col_pl:
        st.markdown("**Places**")
        st.markdown(
            "- Where is the Eiffel Tower located?\n"
            "- Which famous place is located in Turkey?\n"
            "- Compare the Eiffel Tower and the Statue of Liberty."
        )
    with col_f:
        st.markdown("**Failure cases**")
        st.markdown(
            "- Who is the president of Mars?\n"
            "- Tell me about a random unknown person John Doe."
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _render_assistant_message(payload: dict) -> None:
    st.markdown(payload.get("answer", ""))

    classification = payload.get("classification") or {}
    if classification:
        st.caption(
            f"Classification: **{classification.get('query_type', '?')}** "
            f"— {classification.get('reason', '')}"
        )

    sources = payload.get("sources") or []
    if sources:
        with st.expander("Sources used", expanded=False):
            seen: set[tuple[str, str]] = set()
            for s in sources:
                key = (s.get("entity", ""), str(s.get("chunk_index", "")))
                if key in seen:
                    continue
                seen.add(key)
                st.markdown(
                    f"- **{s.get('entity', '')}** "
                    f"({s.get('type', '')}) — "
                    f"{s.get('title', '')} "
                    f"(chunk {s.get('chunk_index', '?')}) — "
                    f"[Wikipedia]({s.get('source_url', '')})"
                )

    if payload.get("context"):
        with st.expander("Retrieved context", expanded=False):
            st.code(payload["context"], language="markdown")


def _looks_like_ollama_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "ollama" in msg or "model" in msg


def _looks_like_chroma_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "chroma" in msg or "collection" in msg or "vector" in msg


# ---------------------------------------------------------------------------
# Render existing chat
# ---------------------------------------------------------------------------
for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
        else:
            _render_assistant_message(msg["payload"])


# ---------------------------------------------------------------------------
# Chat input
# ---------------------------------------------------------------------------
user_query = st.chat_input("Ask a question about the ingested people or places...")
if user_query:
    st.session_state["messages"].append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)

    with st.chat_message("assistant"):
        with st.spinner("Searching local Wikipedia data and asking the local model..."):
            try:
                payload = answer_question(user_query, show_context=show_context)
            except FileNotFoundError as exc:
                st.error(
                    f"{exc}\n\n"
                    "Run the data-pipeline commands listed in the README:\n\n"
                    "```\n"
                    "python scripts/ingest_wikipedia.py\n"
                    "python scripts/build_chunks.py\n"
                    "python scripts/build_vector_store.py\n"
                    "```"
                )
                payload = None
            except Exception as exc:  # noqa: BLE001
                if _looks_like_ollama_error(exc):
                    st.error(
                        f"{exc}\n\n"
                        "Make sure Ollama is running and the models are pulled:\n\n"
                        "```\n"
                        "ollama serve\n"
                        f"ollama pull {config.GENERATION_MODEL}\n"
                        f"ollama pull {config.EMBEDDING_MODEL}\n"
                        "```"
                    )
                elif _looks_like_chroma_error(exc):
                    st.error(
                        f"{exc}\n\n"
                        "Run `python scripts/build_vector_store.py` to "
                        "(re)build the local vector store."
                    )
                else:
                    st.error(f"Unexpected error: {exc}")
                payload = None

        if payload is not None:
            _render_assistant_message(payload)
            st.session_state["messages"].append({"role": "assistant", "payload": payload})
