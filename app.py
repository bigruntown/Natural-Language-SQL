"""Ask-Your-Database — a natural-language interface to a SQL database.

Type a question in plain English; Claude writes the SQL, the guardrails check
it, and the read-only database runs it. Built on the Chinook sample database.

Run with:  streamlit run app.py
"""
from __future__ import annotations

import os

import pandas as pd
import streamlit as st

from nl2sql.database import Database
from nl2sql.guardrails import UnsafeQueryError, enforce_limit, validate
from nl2sql.llm import DEFAULT_MODEL, SQLGenerator

DB_PATH = os.environ.get("NL2SQL_DB", "chinook.db")

EXAMPLES = [
    "Which 5 artists have the most albums?",
    "What is the total revenue per country?",
    "Show the top 10 best-selling tracks by quantity sold.",
    "Which customers spent the most money overall?",
    "How many tracks are in each genre?",
    "What is the average invoice total per billing country?",
]

st.set_page_config(page_title="Ask Your Database", page_icon="🗄️", layout="wide")


def get_api_key() -> str | None:
    """Prefer Streamlit secrets, fall back to the environment variable."""
    try:
        if "ANTHROPIC_API_KEY" in st.secrets:
            return st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        pass
    return os.environ.get("ANTHROPIC_API_KEY")


@st.cache_resource
def load_db() -> Database:
    return Database(DB_PATH)


@st.cache_data(show_spinner=False)
def load_schema() -> str:
    return load_db().get_schema()


def run_pipeline(question: str, model: str, max_rows: int):
    """The full NL -> SQL -> result pipeline, returning (sql, dataframe)."""
    schema = load_schema()
    generator = SQLGenerator(api_key=get_api_key(), model=model)
    raw_sql = generator.generate(question, schema)
    safe_sql = validate(raw_sql)            # raises UnsafeQueryError if bad
    safe_sql = enforce_limit(safe_sql, max_rows)
    df = load_db().run_query(safe_sql)
    return safe_sql, df


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Settings")
    model = st.selectbox(
        "Model",
        [DEFAULT_MODEL, "claude-haiku-4-5-20251001"],
        help="Claude model used to generate SQL.",
    )
    max_rows = st.slider("Max rows returned", 10, 1000, 200, step=10)

    st.divider()
    st.header("🗂️ Schema")
    try:
        for table in load_db().list_tables():
            st.caption(f"• {table}")
    except Exception as exc:  # noqa: BLE001
        st.error(str(exc))

    st.divider()
    if not get_api_key():
        st.warning(
            "No API key detected. Add `ANTHROPIC_API_KEY` to "
            "`.streamlit/secrets.toml` or your environment."
        )


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
st.title("🗄️ Ask Your Database")
st.markdown(
    "Ask a question in plain English. Claude writes the SQL, safety guards "
    "check it's read-only, and it runs against the **Chinook** music-store "
    "database. No SQL knowledge required."
)

st.caption("Try one of these:")
cols = st.columns(3)
clicked_example = None
for i, ex in enumerate(EXAMPLES):
    if cols[i % 3].button(ex, key=f"ex_{i}", use_container_width=True):
        clicked_example = ex

question = st.text_input(
    "Your question",
    value=clicked_example or "",
    placeholder="e.g. Which genre generates the most revenue?",
)

run = st.button("Run query", type="primary")

if run and question.strip():
    try:
        with st.spinner("Translating to SQL and running..."):
            sql, df = run_pipeline(question.strip(), model, max_rows)

        st.subheader("Generated SQL")
        st.code(sql, language="sql")

        st.subheader(f"Results — {len(df):,} row(s)")
        st.dataframe(df, use_container_width=True)

        if not df.empty:
            st.download_button(
                "⬇️ Download CSV",
                df.to_csv(index=False).encode("utf-8"),
                file_name="results.csv",
                mime="text/csv",
            )
    except UnsafeQueryError as exc:
        st.error(f"🛡️ Blocked by safety guard: {exc}")
    except RuntimeError as exc:
        st.error(str(exc))
    except Exception as exc:  # noqa: BLE001
        st.error(f"Query failed: {exc}")
        st.info("Try rephrasing — the model occasionally references a column that doesn't exist.")
elif run:
    st.info("Type a question first.")
