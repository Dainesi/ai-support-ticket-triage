# 02 - AI-Powered Support Ticket Triage with SQL

A FastAPI service that classifies IT support tickets with an LLM and stores them
in SQLite. Instead of asking the model to "answer in JSON" and hoping for valid
syntax, it uses **structured outputs**: the Gemini SDK receives a Pydantic schema
(`response_schema=TicketClassification`) and constrains decoding to it, so
`category` and `priority` always hold one of the allowed values. The reply is
validated again with Pydantic before it touches the database.

**Stack:** Python 3.10+, FastAPI, Google GenAI SDK, Pydantic, SQLite.

## Architecture

```
POST /tickets/triage -> schemas.py (validate input)
                     -> classifier.py (Gemini, structured output)
                     -> database.py (parameterized SQLite)
                     -> TicketResponse (HTTP 201)
```

```
02_triagem_chamados_ia_sql/
├── src/
│   ├── schemas.py       # Pydantic contracts (input, LLM output, API response)
│   ├── classifier.py    # Gemini client, system instruction, error handling
│   ├── database.py      # SQLite persistence, filters and aggregations
│   └── main.py          # FastAPI application
├── tests/               # pytest suite (LLM mocked, no network needed)
├── scripts/smoke_test.py
├── .env.example
├── Makefile
└── requirements.txt
```

## Quick start

```bash
make install                 # venv, dependencies and a .env copy
# edit .env and set GEMINI_API_KEY
make run                     # http://127.0.0.1:8000/docs
make test
```

Without `make`:

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env         # then set GEMINI_API_KEY
uvicorn src.main:app --reload
```

Get a key at <https://aistudio.google.com/apikey>. The model defaults to
`gemini-2.5-flash` and can be changed with `GEMINI_MODEL` if Google retires it.

## Endpoints

| Method | Route                 | Description                                                         |
| :----- | :-------------------- | :------------------------------------------------------------------ |
| POST   | `/tickets/triage`     | Classify and store a ticket. `201`, `422` invalid input, `502` LLM failure. |
| GET    | `/tickets`            | List tickets, newest first. Optional `category`, `priority`, `limit`. |
| GET    | `/tickets/statistics` | Counts grouped by category and priority.                            |
| GET    | `/tickets/{id}`       | One ticket, or `404`.                                               |

```bash
curl -X POST http://127.0.0.1:8000/tickets/triage \
  -H "Content-Type: application/json" \
  -d '{"user": "ana", "description": "Main switch stopped answering ping and finance has no ERP access."}'
```

Allowed values: category `Network | Hardware | Software | Access | Other`,
priority `Low | Medium | High | Critical`.

## Design decisions

- **Separation of instructions and data.** The role and criticality criteria live in the
  system instruction. The user text is sent as content only.
- **Low temperature (0.1)** for consistent classification across repeated calls.
- **Controlled failures.** Network, quota, empty or invalid LLM replies become a
  `ClassificationError`, which the API turns into `502` instead of an unhandled `500`.
  Nothing is stored when classification fails.
- **SQL injection safe.** All queries use `?` parameters. A test stores a
  `DROP TABLE` string to prove it is treated as plain text.
- **Testable by design.** The classifier is a FastAPI dependency and accepts an injected
  client, so the suite never calls the real API.

## Testing

```bash
make test
```

The suite covers validation, structured-output configuration, error mapping, SQL
persistence and filters, aggregation and the HTTP contract. The live battery in
`tests/test_live_classification.py` runs only when `GEMINI_API_KEY` is set and checks:

1. Switch outage affecting a department -> Network / Critical
2. Workstation without video -> Hardware / High (or Medium)
3. New intern account request -> Access / Low or Medium

To exercise the whole stack manually, start the server and run `make smoke`, which
sends six varied tickets and prints the aggregated statistics. Add a screenshot of
`/docs` and of the smoke output to this README for your portfolio.
