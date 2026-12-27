import pytest
from voice_ai.scenarios import CASES,execute_case,make_demo
from voice_ai.workflow import run

@pytest.mark.parametrize("case",CASES,ids=[f"case-{c[0]}" for c in CASES])
def test_assignment(case):
    result=execute_case(case)
    assert result["passed"],result

def test_confirm_and_waitlist():
    store,logs,graph=make_demo()
    result=run(graph,store.visit_id(1),"1","Problem: not spinning. Landmark: Apollo Pharmacy. Come at 9 AM.")
    assert result["status"]=="CONFIRMED"
    assert len(store.schedule())==1
    result=run(graph,store.visit_id(2),"2")
    assert result["status"]=="CANCELLED" and result["waiting_assignment"]["customer_id"]=="C011"
    assert len(store.schedule())==2
    slots=[x["slot_id"] for x in store.slots() if x["visit_id"]]
    assert len(set(slots))==len(slots)
    store.close()

def test_reschedule():
    store,logs,graph=make_demo()
    result=run(graph,store.visit_id(1),"3","Problem: not spinning. Landmark: Apollo Pharmacy. Come at 3 PM.")
    assert result["status"]=="RESCHEDULED"
    assert store.visit(store.visit_id(1))["start_time"]=="15:00"
    store.close()

def test_optout_blocks_another_call():
    store,logs,graph=make_demo()
    run(graph,store.visit_id(1),"Do not call me again")
    calls=len(store.calls())
    result=run(graph,store.visit_id(1),"1","Problem: not spinning. Landmark: Park. Come at 9 AM.")
    assert result["status"]=="DO_NOT_CALL" and len(store.calls())==calls
    store.close()

def test_hindi_and_rag():
    store,logs,graph=make_demo()
    result=run(graph,store.visit_id(1),"1","Meri washing machine kaam nahi kar rahi hai. Landmark: Apollo Pharmacy. Subah 9 baje aaiye.")
    assert result["status"]=="CONFIRMED" and result["details"]["language"]=="Hindi"
    result=run(graph,store.visit_id(1),"What is the inspection charge?")
    assert result["status"]=="FAQ_ANSWERED" and "299" in result["response"]
    assert store.visit(store.visit_id(1))["status"]=="CONFIRMED"
    store.close()

def test_technical_failure():
    store,logs,graph=make_demo()
    with pytest.raises(RuntimeError,match="Controlled demo failure"):
        run(graph,store.visit_id(1),"1","Problem: not spinning. Landmark: Park. Come at 9 AM.",fail=True)
    assert not store.schedule()
    store.close()

def test_optout_preserves_confirmed_booking():
    store,logs,graph=make_demo()
    run(graph,store.visit_id(1),"1","Problem: not spinning. Landmark: Park. Come at 9 AM.")
    result=run(graph,store.visit_id(1),"Do not call me again")
    assert result["status"]=="DO_NOT_CALL"
    assert store.visit(store.visit_id(1))["status"]=="CONFIRMED"
    assert len(store.schedule())==1
    store.close()
