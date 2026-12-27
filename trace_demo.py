"""Run with LANGSMITH_TRACING=true and a valid key, then share both runs in LangSmith."""
from voice_ai.config import Settings
from voice_ai.language import Language
from voice_ai.scenarios import make_demo
from voice_ai.workflow import run
from langchain_core.tracers.langchain import wait_for_all_tracers
s=Settings.load()
if not s.tracing: raise SystemExit("Set LANGSMITH_TRACING=true and LANGSMITH_API_KEY first.")
store,logs,graph=make_demo(Language(s.use_llm,s.gemini_model))
try:
    result=run(graph,store.visit_id(1),"1","Problem: not spinning. Landmark: Apollo Pharmacy. Come at 9 AM.")
    print("Successful run:",result["run_id"],result["status"])
    try:run(graph,store.visit_id(2),"1","Problem: not cooling. Landmark: Park. Come at 10 AM.",fail=True)
    except RuntimeError as e:print("Controlled failed run:",e)
finally:
    wait_for_all_tracers()
    store.close()
