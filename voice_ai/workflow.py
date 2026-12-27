"""Actual LangGraph state machine, including conditional routing and human handoff."""
from voice_ai.tracing import invoke_graph
from typing import TypedDict
from uuid import uuid4
from datetime import datetime,timezone
from time import perf_counter
from langgraph.graph import StateGraph,START,END
from .language import Language,optout,urgent
from .rag import Knowledge

MENU="Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
ASK="Please share the appliance problem, address landmark, and an exact preferred time."

class State(TypedDict,total=False):
    run_id: str
    visit_id: str
    choice: str
    detail_text: str
    question: str
    fail: bool
    intent: str
    details: dict
    rag: dict
    forced: tuple
    transcript: list
    path: list
    status: str
    reason: str
    human_handoff: bool
    alternatives: list
    waiting_assignment: dict | None
    response: str
    blocked: bool

def build_graph(store,logs,language,knowledge):
    def calling(s):
        vid=s["visit_id"]; visit=store.visit(vid)
        choice=s["choice"].strip()
        transcript=[{"speaker":"agent","text":MENU}]
        if visit["do_not_call"]:
            return {"intent":"opt_out","blocked":True,"transcript":[{"speaker":"system","text":"Outbound call skipped: previously opted out."}],"path":["Calling Agent"],"details":{}}
        transcript.append({"speaker":"customer","text":choice or "[NO ANSWER]"})
        # Use explicit deterministic DTMF; free text via LangChain.
        if not choice or choice.lower() in ("no answer","[no answer]"): intent="no_answer"; d={}
        elif choice in ("1","2","3"): intent={"1":"confirm","2":"cancel","3":"reschedule"}[choice]; d={}
        elif choice.isdigit(): intent="invalid"; d={}
        else:
            d=language.extract(choice,appliance=visit["appliance"]).model_dump()
            intent=d["intent"]
        store.record(s["run_id"],vid,"calling",choice or "[NO ANSWER]",intent)
        if intent in ("confirm","reschedule"): transcript.append({"speaker":"agent","text":("Thank you for confirming. " if intent=="confirm" else "I can help you reschedule. ")+ASK})
        return {"intent":intent,"details":d,"transcript":transcript,"path":["Calling Agent"]}
    def call_route(s):
        if s.get("blocked"): return "decision"
        if s.get("details",{}).get("urgent"): return "decision"
        # Explicit opt-out/cancel take precedence over questions in later fields.
        if s["intent"] in ("cancel","no_answer","invalid","opt_out","unavailable"): return "decision"
        if s["intent"]=="question": return "rag"
        if s["intent"] in ("confirm","reschedule"): return "detail"
        if s.get("question"): return "rag"
        return "decision"
    def detail(s):
        text=s.get("detail_text","").strip()
        old=s.get("details",{})
        visit=store.visit(s["visit_id"])
        details=language.extract(text,s["intent"],visit["appliance"]).model_dump() if text else {}
        # Prefer newest stated follow-up fields while preserving earlier extraction.
        merged={**old,**{k:v for k,v in details.items() if v is not None and v!=""}}
        if urgent(text) or old.get("urgent"): merged["urgent"]=True
        intent=details.get("intent",s["intent"])
        if intent=="unknown": intent=s["intent"]
        transcript=s["transcript"]+([{"speaker":"customer","text":text}] if text else [{"speaker":"system","text":"No follow-up details provided."}])
        store.record(s["run_id"],s["visit_id"],"detail",text or "[MISSING DETAILS]",intent)
        return {"details":merged,"intent":intent,"transcript":transcript,"path":s["path"]+["Detail Agent"]}
    def detail_route(s):
        if s["intent"] in ("cancel","opt_out","unavailable") or s.get("details",{}).get("urgent"): return "decision"
        return "rag" if s["intent"]=="question" or s.get("question") or s.get("details",{}).get("question") else "decision"
    def rag(s):
        question=s.get("question") or s.get("details",{}).get("question") or s["choice"]
        result=knowledge.ask(question)
        transcript=s["transcript"]+[{"speaker":"customer","text":question},{"speaker":"agent","text":result["answer"]}]
        store.record(s["run_id"],s["visit_id"],"faq",question,"supported" if result["supported"] else "unknown")
        return {"rag":result,"transcript":transcript,"path":s["path"]+["RAG"]}
    def decision(s):
        if s.get("fail"): raise RuntimeError("Controlled demo failure: simulated scheduling service outage")
        details=s.get("details",{})
        intent=s["intent"]; forced=None
        if details.get("urgent"):
            forced=("URGENT_HANDOFF","Burning smell or similar hazard flagged; urgent human review.")
        elif s.get("rag") and not s["rag"]["supported"]:
            forced=("HUMAN_HANDOFF","FAQ and price list do not support the requested answer.")
        elif intent=="question" and s.get("rag",{}).get("supported"):
            # Answering a question alone must not confirm/release a booking.
            v=store.visit(s["visit_id"])
            result={"status":"FAQ_ANSWERED","reason":"Answered using retrieved source; appointment state unchanged.","human_handoff":False,"alternatives":[],"waiting_assignment":None}
            return {**result,"path":s["path"]+["Decision Agent"],"response":s["rag"]["answer"]}
        result=store.decide(s["visit_id"],intent,details,forced)
        messages={
            "CONFIRMED":"Your repair visit is confirmed.",
            "RESCHEDULED":"Your repair visit has been rescheduled.",
            "CANCELLED":"Your repair visit has been cancelled.",
            "INVALID_INPUT":"Invalid option. Please select 1, 2 or 3.",
            "NO_ANSWER":"No response recorded; appointment remains pending.",
            "DO_NOT_CALL":"Your opt-out is recorded. We will not call again.",
            "PENDING_RESCHEDULE":"Would you prefer to cancel or reschedule?",
            "CLARIFICATION_REQUIRED":"Please provide a clear problem, landmark and exact time. Support will follow up.",
            "SLOT_UNAVAILABLE":"That slot is unavailable. Available times: "+", ".join(result["alternatives"]),
            "URGENT_HANDOFF":"Your issue is marked urgent and escalated to our support team.",
            "HUMAN_HANDOFF":"A human support agent will review your request."}
        msg=messages.get(result["status"],result["reason"])
        if s.get("rag",{}).get("supported"): msg=s["rag"]["answer"]+" "+msg
        return {**result,"path":s["path"]+["Decision Agent"],"response":msg}
    def handoff(s):
        return {"path":s["path"]+["Human Handoff"],"human_handoff":True}
    def persist(s):
        transcript=s["transcript"]+[{"speaker":"agent","text":s["response"]}]
        doc={k:s.get(k) for k in ("run_id","visit_id","status","reason","details","rag","human_handoff","alternatives","waiting_assignment","path")}
        doc.update(transcript=transcript,created_at=datetime.now(timezone.utc).isoformat())
        logs.save(doc)
        return {"transcript":transcript}
    g=StateGraph(State)
    for name,fn in [("calling",calling),("detail",detail),("rag",rag),("decision",decision),("handoff",handoff),("persist",persist)]:g.add_node(name,fn)
    g.add_edge(START,"calling")
    g.add_conditional_edges("calling",call_route,{"detail":"detail","rag":"rag","decision":"decision"})
    g.add_conditional_edges("detail",detail_route,{"rag":"rag","decision":"decision"})
    g.add_edge("rag","decision")
    g.add_conditional_edges("decision",lambda s:"handoff" if s["human_handoff"] else "persist",{"handoff":"handoff","persist":"persist"})
    g.add_edge("handoff","persist");g.add_edge("persist",END)
    return g.compile()

def run(
    graph,
    visit_id,
    choice,
    detail="",
    question="",
    fail=False
):

    uid = uuid4()
    start = perf_counter()

    result = invoke_graph(
        graph,
        {
            "run_id": str(uid),
            "visit_id": visit_id,
            "choice": choice,
            "detail_text": detail,
            "question": question,
            "fail": fail
        },
        config={
            "run_id": uid,
            "run_name": (
                "voice-ai-agent-controlled-failure"
                if fail
                else "voice-ai-agent"
            )
        }
    )

    result["elapsed_ms"] = round(
        (perf_counter() - start) * 1000,
        2
    )

    return result
