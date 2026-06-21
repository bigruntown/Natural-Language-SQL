# 🗄️ Ask Your Database — Natural Language → SQL

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Python](https://img.shields.io/badge/Python-3.12-blue.svg)
![Built with](https://img.shields.io/badge/Built%20with-Streamlit%20%2B%20Claude-ff4b4b.svg)
[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://YOUR-APP-NAME.streamlit.app)

> **🔗 Live demo:** _deploy on Streamlit Community Cloud, then replace `YOUR-APP-NAME`
> in the badge link above with your real app URL._

Ask a database questions in plain English. Claude translates the question into
SQL, a safety layer verifies the query is read-only, and it runs against a live
SQLite database — no SQL knowledge required.

Built on the **Chinook** sample database (a digital music store: artists,
albums, tracks, customers, invoices).

> _"Which 5 artists have the most albums?"_ →
> ```sql
> SELECT ar.Name, COUNT(al.AlbumId) AS albums
> FROM Artist ar JOIN Album al ON al.ArtistId = ar.ArtistId
> GROUP BY ar.Name ORDER BY albums DESC LIMIT 5;
> ```
> → Iron Maiden (21), Led Zeppelin (14), Deep Purple (11) …

---

## Why this project

Text-to-SQL is genuinely useful — it lets non-technical people self-serve
answers — but it's only safe if you treat the model's output as **untrusted
input**. This project is built around that idea: the interesting engineering
isn't calling the LLM, it's everything that wraps it.

## How it works

```
  ┌──────────────┐   question + schema   ┌──────────┐
  │  Streamlit   │ ────────────────────► │  Claude  │
  │      UI      │                       │  Haiku   │
  └──────────────┘ ◄──────── SQL ─────── └──────────┘
         │                                     
         ▼                                     
  ┌──────────────┐  reject if unsafe           
  │  Guardrails  │ ──────────────► ✋ blocked   
  │ (validation) │                              
  └──────┬───────┘                              
         │ safe SELECT + LIMIT                  
         ▼                                      
  ┌──────────────┐                              
  │  SQLite DB   │  opened read-only (mode=ro)  
  │  (Chinook)   │                              
  └──────────────┘                              
```

1. **Schema introspection** — the app reads every table, column, type, and
   foreign-key relationship from the database and gives that context to the
   model, so it can write correct JOINs.
2. **Generation** — Claude (`claude-haiku-4-5`) returns a single SELECT query.
3. **Guardrails** — before anything touches the database, the query is
   statically validated (see security below).
4. **Read-only execution** — results come back as a table you can browse and
   download as CSV.

## Security — defence in depth

The SQL is written by a language model, so three independent layers protect the
database:

| Layer | Guard |
|-------|-------|
| **1. Static validation** | Single statement only (no stacked `;` queries); must begin with `SELECT`/`WITH`; rejects any `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `PRAGMA`, `ATTACH`, … keyword. |
| **2. Row limiting** | A `LIMIT` is injected if the query doesn't cap its own rows, so a careless query can't pull an entire table. |
| **3. Read-only engine** | The SQLite connection is opened in `mode=ro`. Even a query that defeated layers 1–2 physically cannot write — the engine raises *"attempt to write a readonly database"*. |

## Tech stack

- **Python** · **Streamlit** (UI) · **Anthropic Claude API** (`anthropic` SDK)
- **SQLite** + **pandas** for query execution and result handling

## Project structure

```
nl2sql/
├── app.py                 # Streamlit UI + the NL→SQL→result pipeline
├── setup_database.py      # one-command Chinook download
├── nl2sql/
│   ├── database.py        # read-only connection, schema reader, executor
│   ├── guardrails.py      # SQL safety validation + LIMIT enforcement
│   └── llm.py             # Claude API call (question + schema → SQL)
├── requirements.txt
└── README.md
```

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Download the Chinook sample database
python setup_database.py

# 3. Add your Anthropic API key (get one at console.anthropic.com)
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
#   then edit the file and paste your key
#   — or just:  export ANTHROPIC_API_KEY=sk-ant-...

# 4. Run
streamlit run app.py
```

The app opens at `http://localhost:8501`.

## Example questions

- What is the total revenue per country?
- Show the top 10 best-selling tracks by quantity sold.
- Which customers spent the most money overall?
- How many tracks are in each genre?
- What is the average invoice total per billing country?

## Possible extensions

- Cache repeated questions to cut API calls
- Show the model a few example question→SQL pairs (few-shot) for tougher joins
- Swap Chinook for any SQLite file via the `NL2SQL_DB` environment variable
- Add a "explain this query" mode that narrates the generated SQL in English

---

Built by **James Ohiokhai** · [github.com/bigruntown](https://github.com/bigruntown)
