import faulthandler
import time

from voice_ai.config import Settings
from voice_ai.store import Store, Logs
from voice_ai.language import Language
from voice_ai.rag import Knowledge
from voice_ai.workflow import build_graph


store = None
logs = None
stage = "Configuration"

# Print the Python call stack if startup hangs.
faulthandler.dump_traceback_later(25, repeat=False)

try:

    print("=" * 55, flush=True)
    print("VOICE AI AGENT - STARTUP DIAGNOSTICS", flush=True)
    print("=" * 55, flush=True)

    start = time.perf_counter()

    # Step 1: Configuration
    print("\n[1/6] Loading configuration...", flush=True)

    settings = Settings.load()

    print("Configuration loaded successfully.", flush=True)
    print("Application mode:", settings.mode, flush=True)
    print("LLM enabled:", settings.use_llm, flush=True)
    print("Tracing enabled:", settings.tracing, flush=True)

    # Step 2: PostgreSQL
    stage = "PostgreSQL"

    print("\n[2/6] Connecting to PostgreSQL...", flush=True)

    store = Store(
        settings.database_url
        if settings.mode == "live"
        else ""
    )

    print("PostgreSQL initialization successful.", flush=True)

    # Step 3: MongoDB
    stage = "MongoDB"

    print("\n[3/6] Connecting to MongoDB...", flush=True)

    logs = Logs(
        settings.mongodb_uri
        if settings.mode == "live"
        else "",
        settings.mongodb_database
    )

    print("MongoDB initialization successful.", flush=True)

    # Step 4: LangChain
    stage = "LangChain"

    print("\n[4/6] Initializing LangChain...", flush=True)

    language = Language(
        settings.use_llm,
        settings.gemini_model
    )

    print("LangChain initialized successfully.", flush=True)

    # Step 5: RAG
    stage = "RAG"

    print("\n[5/6] Loading RAG and FAISS...", flush=True)

    kb = Knowledge(language.model)

    print("RAG initialized successfully.", flush=True)

    # Step 6: LangGraph
    stage = "LangGraph"

    print("\n[6/6] Building LangGraph workflow...", flush=True)

    graph = build_graph(
        store,
        logs,
        language,
        kb
    )

    print("LangGraph initialized successfully.", flush=True)

    elapsed = time.perf_counter() - start

    print("\n" + "=" * 55, flush=True)
    print("ALL SERVICES INITIALIZED SUCCESSFULLY", flush=True)
    print(f"Total startup time: {elapsed:.2f} seconds")
    print("=" * 55, flush=True)

except Exception as e:

    print("\nSTARTUP FAILED!", flush=True)
    print("Failed component:", stage, flush=True)
    print("Error type:", type(e).__name__, flush=True)

    if getattr(e, "sqlstate", None):
        print("SQLSTATE:", e.sqlstate, flush=True)

finally:

    faulthandler.cancel_dump_traceback_later()

    if store is not None:
        store.close()

    if logs is not None:
        logs.close()