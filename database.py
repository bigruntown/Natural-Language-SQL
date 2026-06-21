"""Natural-language -> SQL translation via the Claude API.

Uses the official ``anthropic`` Python SDK. The API key is read from the
``ANTHROPIC_API_KEY`` environment variable (or passed explicitly). It is never
hard-coded — see the README for setup.
"""
from __future__ import annotations

import os
import re

from anthropic import Anthropic

# Current fast/cheap model. The dated snapshot is claude-haiku-4-5-20251001.
DEFAULT_MODEL = "claude-haiku-4-5"

SYSTEM_PROMPT = """\
You are a precise text-to-SQL translator for a SQLite database.

You are given the database schema and a user question. Return a SINGLE
read-only SQLite SELECT query that answers the question.

Rules:
- Output ONLY the SQL query. No explanation, no markdown, no commentary.
- Use valid SQLite syntax.
- Read-only only: never INSERT, UPDATE, DELETE, DROP, ALTER, or CREATE.
- Only reference tables and columns that exist in the schema below.
- Prefer explicit JOINs using the foreign-key relationships shown.
- When the question implies a ranking or "top N", use ORDER BY and LIMIT.
- If the question cannot be answered from the schema, return exactly:
  SELECT 'Question cannot be answered from this database.' AS error;
"""

_FENCE_RE = re.compile(r"```(?:sql)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def _extract_sql(text: str) -> str:
    """Pull the SQL out of the model's reply, tolerating stray markdown."""
    text = text.strip()
    fenced = _FENCE_RE.search(text)
    if fenced:
        return fenced.group(1).strip()
    return text


class SQLGenerator:
    """Wraps a Claude client and turns questions into SQL strings."""

    def __init__(self, api_key: str | None = None, model: str = DEFAULT_MODEL):
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError(
                "No API key found. Set the ANTHROPIC_API_KEY environment "
                "variable or add it to .streamlit/secrets.toml."
            )
        self.client = Anthropic(api_key=key)
        self.model = model

    def generate(self, question: str, schema: str) -> str:
        """Return a raw SQL string for ``question`` given ``schema``."""
        message = self.client.messages.create(
            model=self.model,
            max_tokens=600,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Database schema:\n{schema}\n\nQuestion: {question}",
                }
            ],
        )
        # Concatenate any text blocks in the response.
        text = "".join(
            block.text for block in message.content if block.type == "text"
        )
        return _extract_sql(text)
