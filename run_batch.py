"""Complete 10-visit synthetic call demonstration using isolated data."""
from voice_ai.config import Settings
from voice_ai.language import Language
from voice_ai.scenarios import make_demo
from voice_ai.workflow import run
from voice_ai.store import BOOKINGS

s=Settings.load()
store,logs,graph=make_demo(Language(s.use_llm,s.gemini_model))
try:
    for i,tid,slot,appliance in BOOKINGS:
        choice,detail=("1",f"Problem: not working. Landmark: Mock Landmark {i}. Preferred time: {slot}.")
        if i==2:choice,detail="2",""
        if i==4:choice,detail="7",""
        if i==5:choice,detail="1","AC has a burning smell."
        if i==8:choice,detail="",""
        result=run(graph,store.visit_id(i),choice,detail)
        print(f"{result['visit_id']}: {result['status']} | {result['reason']}")
    print("\nFinal technician schedule:")
    for row in store.schedule():print(row)
finally:store.close()
