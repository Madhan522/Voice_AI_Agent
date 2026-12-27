"""Assignment scenarios are isolated; never mutate shared cloud booking data during tests."""
from .store import Store,Logs
from .language import Language
from .rag import Knowledge
from .workflow import build_graph,run

CASES=[
 (1,"Presses 7","7","","INVALID_INPUT"),
 (2,"Does not answer","","","NO_ANSWER"),
 (3,"Confirms then unavailable","1","Actually, I will not be home.","PENDING_RESCHEDULE"),
 (4,"Vague time","1","Problem: not spinning. Landmark: Apollo Pharmacy. Come sometime after lunch, maybe.","CLARIFICATION_REQUIRED"),
 (5,"Requests fully booked slot","3","Problem: not spinning. Landmark: Apollo Pharmacy. Come at 10 AM.","SLOT_UNAVAILABLE"),
 (6,"Burning smell","1","My washing machine has a burning smell.","URGENT_HANDOFF"),
 (7,"Unknown repair cost","How much will the repair cost?","","HUMAN_HANDOFF"),
 (8,"Do not call again","Do not call me again","","DO_NOT_CALL"),
]

def make_demo(language=None):
    store=Store(); logs=Logs(); lang=language or Language()
    return store,logs,build_graph(store,logs,lang,Knowledge(lang.model))

def execute_case(case,language=None):
    i,name,choice,detail,expected=case
    store,logs,graph=make_demo(language)
    try:
        result=run(graph,store.visit_id(1),choice,detail)
        v=store.visit(store.visit_id(1))
        evidence={"slot_id":v["slot_id"],"do_not_call":v["do_not_call"],"call_records":len(store.calls()),"handoff_documents":len(logs.query(True))}
        passed=result["status"]==expected and evidence["call_records"]>=1
        if i in (1,2,3,5,8): passed=passed and bool(evidence["slot_id"])
        if i in (4,6,7): passed=passed and evidence["handoff_documents"]==1
        if i==5: passed=passed and bool(result["alternatives"]) and "10:00" not in result["alternatives"]
        if i==8: passed=passed and evidence["do_not_call"]==1
        return {"case":i,"behaviour":name,"expected":expected,"actual":result["status"],"passed":passed,"run_id":result["run_id"],"elapsed_ms":result["elapsed_ms"],"reason":result["reason"],"path":" → ".join(result["path"]),"evidence":evidence,"result":result}
    finally: store.close();logs.close()
