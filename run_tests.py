import json
from voice_ai.config import Settings
from voice_ai.scenarios import CASES,execute_case
from voice_ai.language import Language

if __name__=="__main__":
    settings=Settings.load()
    lang=Language(settings.use_llm,settings.gemini_model)
    results=[execute_case(c,lang) for c in CASES]
    for r in results:print(f"Case {r['case']}: {'PASS' if r['passed'] else 'FAIL'} — {r['actual']}")
    with open("test_results.json","w",encoding="utf-8") as out:json.dump(results,out,ensure_ascii=False,indent=2)
    try:
        from langchain_core.tracers.langchain import wait_for_all_tracers
        wait_for_all_tracers()
    except ImportError:pass
    raise SystemExit(0 if all(r["passed"] for r in results) else 1)
