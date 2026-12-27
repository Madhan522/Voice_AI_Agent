# Shramii — Voice AI Agent

A text-based multi-agent repair-appointment confirmation system for the assignment. The app uses LangGraph to route three agents, LangChain for prompt-based Gemini structured extraction, FAISS retrieval over authored FAQ and price data, PostgreSQL scheduling, MongoDB conversation logs and LangSmith tracing.

## Quick start (Windows / VS Code)

Open this folder in VS Code and run in PowerShell (Python 3.12 recommended; tested on Python 3.12):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python -m streamlit run app.py
```

By default **demo** mode runs the real LangGraph and FAISS workflow with a deterministic English/Hinglish/Hindi pattern extractor, an isolated in-memory SQLite replica of the SQL schema and in-memory Mongo-style documents. These local substitutes are for development/testing, not the assignment's final database evidence. No API keys or external database are needed for this mode. Demo state resets with the session/reset button. No real calls are made.

## Full assignment mode (PostgreSQL, MongoDB, Gemini, LangSmith)

1. Create a PostgreSQL database named `voice_ai` in pgAdmin or use a cloud database (Supabase/Neon). Use a direct connection or compatible session pooler, TLS for remote service. Use MongoDB Community or Atlas. Optional local Docker: `docker compose up -d`.
2. In `.env`, set:

```dotenv
APP_MODE=live
DATABASE_URL=postgresql://voice_ai:voice_ai_local@localhost:5432/voice_ai
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DATABASE=voice_ai
USE_LLM=true
GOOGLE_API_KEY=your_key
GEMINI_MODEL=your_available_gemini_model_id
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_key
LANGSMITH_PROJECT=voice-ai-agent
```

Use your real configured database credentials, not the example credentials unless using the included local Docker services. Obtain the Gemini API key at https://aistudio.google.com/apikey and select a model available to your account supporting structured output. Get a LangSmith API key at https://smith.langchain.com/. If your LangSmith account requires agent/environment addressing, configure the variables shown in .env.example. Never upload .env or secrets.toml to GitHub.

3. Run `python -m streamlit run app.py`. The SQL schema and date-qualified mock seed rows initialise automatically. The app starts with 14 fictional customers, 10 pre-booked visits, 3 technicians, 4 waiting customers, and six fixed one-hour slots per technician. Data date uses Asia/Kolkata tomorrow. No real phone numbers are used.
4. Run a call scenario in live mode to populate PostgreSQL and MongoDB. Inspect `database/schema.sql`, `database/schedule.sql` (uses the database session's current date, set it to Asia/Kolkata first), and `database/mongo_queries.js`.
5. Run `python trace_demo.py` after configuring LangSmith. It creates a true successful execution and a controlled technical failure inside the graph using isolated data. Inspect and share the actual trace links from LangSmith; no fake trace IDs are included.

### Database rationale

PostgreSQL is the system of record for relational customers, technicians, visits, slots, waiting list, call responses and final schedules. Foreign keys and unique slot IDs protect referential integrity and prevent duplicate reservations. All slots are fixed one-hour, non-overlapping inventory. A PostgreSQL transaction-scoped advisory lock serializes scheduling operations across processes. Rebooking updates the original visit and fills a compatible freed slot atomically. Pending cases hold their reservation; only confirmed, rescheduled or wait-list allocated visits are in final_schedule. Waiting-list assignment uses first compatible priority, preferred period, specialization and opt-out status.

MongoDB stores flexible transcripts, extracted JSON, decisions and escalation metadata in one document per run. Query `{human_handoff: true}` for cases requiring a human. PostgreSQL and MongoDB are not in a distributed transaction: a Mongo failure can occur after SQL commit; a production outbox/reconciliation is proposed in the integration design. The mock simulation is not a production telephony service.

### Implementation decisions

- LangGraph has Calling, Detail, RAG, Decision, Human Handoff and Persist nodes. Conditional routes govern invalid entries, questions and escalation.
- LangChain uses Gemini structured output when credentials are configured; demo uses RunnableLambda + explicit extraction patterns and a Pydantic schema. Model prompts do not invent unknown fields. Critical opt-out/urgency cues receive deterministic overrides. Scheduling is never delegated to the LLM or generated SQL.
- RAG uses LangChain Document objects and FAISS with a small network-free hashed lexical embedding of bilingual FAQs/keywords (not a neural semantic embedding). This is intentionally conservative for the small corpus. The model uses retrieved context, but the authored answer is returned only when the topic is supported. Exact general repair cost intentionally absent.
- Customers who confirm then retract are left pending and asked for cancellation/rescheduling; no-answer and invalid-key cases remain reserved. Vague/missing details escalate after a simulated unavailable clarification. Opt-out blocks subsequent calls without treating it as consent to cancel.
- For privacy and assignment scope, no actual telephony, speech-to-text, public caller IDs or real customer data are included.

## Run tests

```powershell
python -m pytest -q
python run_tests.py
python run_batch.py
```

The eight required tests exercise actual LangGraph nodes and isolated demo stores, plus six extra tests. They do not alter persistent live booking data. `run_tests.py` uses configured LLM if enabled and writes test_results.json. The included test results were generated in deterministic demo mode. `run_batch.py` simulates all ten original visits.

## Streamlit Community Cloud deployment

1. Push all project files except credentials and virtual environments to a GitHub repository.
2. Go to https://share.streamlit.io/ and create an app; select the repository, branch, main file `app.py` and Python 3.12.
3. Paste `.streamlit/secrets.toml.example` values into deployment secrets, replacing every placeholder. Cloud app cannot access your local PostgreSQL/MongoDB localhost; use remotely reachable TLS endpoints and appropriately scoped network access.
4. Deploy. Smoke-test every page and the eight scenarios. For a public demo, use demo mode or restrict access to the live mock DB and protect costly API calls. Do not expose real customer information.

## Key files

- `app.py`: Streamlit dashboard, call simulator, schedule, FAQ, human handoff, test lab and monitoring.
- `voice_ai/workflow.py`: LangGraph nodes and routing.
- `voice_ai/language.py`: LangChain model and extraction schema.
- `voice_ai/rag.py`: FAISS retrieval and grounded answer.
- `voice_ai/store.py`: PostgreSQL/SQLite stores, MongoDB/demo logging, mock seeding and booking transactions.
- `database/`: SQL schema, schedule query, MongoDB example query.
- `data/`: FAQ, mock price list and ten JSONL training examples (no training needed).
- `docs/`: agent flow and proposed integration design, demo script.
- `tests/`: eight mandatory and six supplementary automated tests.
- `trace_demo.py`: actual trace generation once secrets are configured.

## Submission checklist

- Source repository and this README.
- Show real PostgreSQL schema, tomorrow’s schedule query, real MongoDB document and human-handoff query.
- Run all eight expected cases; export the results.
- Include ten JSONL examples and flow/integration design.
- Record the three-minute demo and share two real LangSmith trace links.
- Be ready to explain the implementation in a 20-minute review.

The repository is a complete text simulation implementation. Demo tests have been executed locally. Real cloud database connectivity, Gemini response quality, LangSmith upload and actual Streamlit cloud hosting require your credentials and must be verified after configuration.
