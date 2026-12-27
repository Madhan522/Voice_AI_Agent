import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
def tomorrow():
    return (datetime.now(ZoneInfo("Asia/Kolkata")).date()+timedelta(days=1)).isoformat()

CUSTOMERS = [
 ("Arun Kumar","Porur","English"),("Priya","Velachery","English"),
 ("Rahul Sharma","Guindy","Hindi"),("Sneha","Vadapalani","English"),
 ("Amit Kumar","T. Nagar","Hindi"),("Divya","Ramapuram","English"),
 ("Rohit","Ashok Nagar","Hindi"),("Meena","Kodambakkam","English"),
 ("Vikram","Anna Nagar","English"),("Anjali","Adyar","Hindi"),
 ("Karthik","Porur","English"),("Deepak","Guindy","Hindi"),
 ("Nisha","Velachery","English"),("Suresh","Ramapuram","English")]
TECHS = [("T001","Rajesh","Washing Machine,Refrigerator"),("T002","Sanjay","Air Conditioner,Refrigerator"),("T003","Murugan","Washing Machine,Microwave")]
TIMES = ["09:00","10:00","11:00","14:00","15:00","16:00"]
BOOKINGS = [(1,"T001","09:00","Washing Machine"),(2,"T001","10:00","Refrigerator"),(3,"T001","11:00","Washing Machine"),(4,"T001","14:00","Refrigerator"),(5,"T002","09:00","Air Conditioner"),(6,"T002","10:00","Refrigerator"),(7,"T002","11:00","Air Conditioner"),(8,"T003","09:00","Microwave"),(9,"T003","10:00","Washing Machine"),(10,"T003","11:00","Microwave")]
WAITING = [("W001","C011","Refrigerator","morning",1),("W002","C012","Air Conditioner","morning",2),("W003","C013","Washing Machine","afternoon",3),("W004","C014","Microwave","any",4)]

class Store:
    def __init__(self, url="", date=None):
        self.date=date or tomorrow()
        self.pg=bool(url)
        self.lock=threading.RLock()
        if self.pg:
            import psycopg
            from psycopg.rows import dict_row
            self.conn=psycopg.connect(url, row_factory=dict_row, connect_timeout=10)
        else:
            self.conn=sqlite3.connect(":memory:",check_same_thread=False)
            self.conn.row_factory=sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys=ON")
        with self.tx() as c:
            for stmt in (ROOT/"database/schema.sql").read_text(encoding="utf-8-sig").split(";"):
                if stmt.strip(): self.q(c,stmt)
            self.seed(c)

    def q(self,c,sql,params=()):
        return c.execute(sql.replace("?","%s") if self.pg else sql,params)

    @contextmanager
    def tx(self):
        with self.lock:
            try:
                if self.pg:
                    # Serialize booking mutations, including across app processes.
                    self.conn.execute("SELECT pg_advisory_xact_lock(734211)")
                else:
                    self.conn.execute("BEGIN IMMEDIATE")
                yield self.conn
                self.conn.commit()
            except Exception:
                self.conn.rollback()
                raise

    def rows(self,c,sql,params=()):
        return [dict(r) for r in self.q(c,sql,params).fetchall()]

    def seed(self,c):
        def insert(sql, p): self.q(c,sql+" ON CONFLICT DO NOTHING",p)
        for i,(name,loc,lang) in enumerate(CUSTOMERS,1):
            insert("INSERT INTO customers(customer_id,name,location,language) VALUES (?,?,?,?)",(f"C{i:03}",name,loc,lang))
        for t in TECHS: insert("INSERT INTO technicians VALUES (?,?,?)",t)
        for tid,_,_ in TECHS:
            for start in TIMES:
                end=f"{int(start[:2])+1:02}:00"
                insert("INSERT INTO technician_slots VALUES (?,?,?,?,?)",(self.slot_id(tid,start),tid,self.date,start,end))
        for i,tid,start,appliance in BOOKINGS:
            # Date-qualified visit IDs allow persistent tomorrow snapshots.
            insert("INSERT INTO visits(visit_id,customer_id,appliance,visit_date,slot_id,status) VALUES (?,?,?,?,?,?)",
                   (self.visit_id(i),f"C{i:03}",appliance,self.date,self.slot_id(tid,start),"BOOKED"))
        for wid,cid,app,pref,p in WAITING:
            insert("INSERT INTO waiting_list(waiting_id,customer_id,appliance,visit_date,preference,priority) VALUES (?,?,?,?,?,?)",
                   (wid+"-"+self.date,cid,app,self.date,pref,p))
    def slot_id(self,tid,start): return f"{self.date}-{tid}-{start}"
    def visit_id(self,i): return f"{self.date}-V{i:03}"
    def visit(self,vid):
        with self.tx() as c:
            r=self.rows(c,"SELECT v.*, c.name,c.language,c.do_not_call,c.location,s.start_time,s.technician_id FROM visits v JOIN customers c ON v.customer_id=c.customer_id LEFT JOIN technician_slots s ON v.slot_id=s.slot_id WHERE v.visit_id=? AND v.visit_date=?",(vid,self.date))
            if not r: raise ValueError("Unknown visit for tomorrow")
            return r[0]
    def visits(self):
        with self.tx() as c:
            return self.rows(c,"SELECT v.visit_id,v.customer_id,c.name,c.location,c.language,c.do_not_call,v.appliance,v.status,s.technician_id,s.start_time,v.reason FROM visits v JOIN customers c ON c.customer_id=v.customer_id LEFT JOIN technician_slots s ON s.slot_id=v.slot_id WHERE v.visit_date=? ORDER BY v.visit_id",(self.date,))
    def waiting(self):
        with self.tx() as c: return self.rows(c,"SELECT * FROM waiting_list WHERE visit_date=? ORDER BY priority",(self.date,))
    def slots(self):
        with self.tx() as c:
            return self.rows(c,"SELECT s.*,t.name,t.specialization,v.visit_id FROM technician_slots s JOIN technicians t ON s.technician_id=t.technician_id LEFT JOIN visits v ON v.slot_id=s.slot_id WHERE s.visit_date=? ORDER BY s.start_time,s.technician_id",(self.date,))
    def calls(self):
        with self.tx() as c: return self.rows(c,"SELECT r.* FROM call_responses r JOIN visits v ON r.visit_id=v.visit_id WHERE v.visit_date=? ORDER BY created_at",(self.date,))
    def record(self,run,vid,stage,response,status):
        with self.tx() as c:
            self.q(c,"INSERT INTO call_responses VALUES (?,?,?,?,?,?,?)",(str(uuid4()),run,vid,stage,response,status,datetime.now(ZoneInfo("Asia/Kolkata")).isoformat()))
    def schedule(self):
        with self.tx() as c:
            return self.rows(c,"""SELECT t.technician_id,t.name AS technician,s.start_time,s.end_time,c.name AS customer,v.appliance,v.status,f.reason
            FROM final_schedule f JOIN visits v ON f.visit_id=v.visit_id JOIN technician_slots s ON f.slot_id=s.slot_id
            JOIN technicians t ON t.technician_id=s.technician_id JOIN customers c ON c.customer_id=v.customer_id
            WHERE s.visit_date=? ORDER BY t.technician_id,s.start_time""",(self.date,))
    def _set(self,c,vid,status,reason,slot,details):
        self.q(c,"DELETE FROM final_schedule WHERE visit_id=?",(vid,))
        self.q(c,"UPDATE visits SET slot_id=?, status=?, reason=?, problem=COALESCE(?,problem), landmark=COALESCE(?,landmark) WHERE visit_id=?",
               (slot,status,reason,details.get("problem"),details.get("landmark"),vid))
        if slot and status in ("CONFIRMED","RESCHEDULED","WAITLIST_SCHEDULED"):
            self.q(c,"INSERT INTO final_schedule VALUES (?,?,?)",(vid,slot,reason))
    def _available(self,c,appliance,vid):
        return [r for r in self.rows(c,"SELECT s.*,t.specialization FROM technician_slots s JOIN technicians t ON t.technician_id=s.technician_id LEFT JOIN visits v ON v.slot_id=s.slot_id WHERE s.visit_date=? AND (v.visit_id IS NULL OR v.visit_id=?) ORDER BY s.start_time,s.technician_id",(self.date,vid)) if appliance in r["specialization"].split(",")]
    def _fill(self,c,slot):
        if not slot: return None
        row=self.rows(c,"SELECT s.*,t.specialization FROM technician_slots s JOIN technicians t ON t.technician_id=s.technician_id WHERE s.slot_id=?",(slot,))[0]
        if self.rows(c,"SELECT visit_id FROM visits WHERE slot_id=?",(slot,)): return None
        options=self.rows(c,"SELECT w.* FROM waiting_list w JOIN customers c ON c.customer_id=w.customer_id WHERE w.visit_date=? AND w.status='WAITING' AND c.do_not_call=0 ORDER BY w.priority,w.waiting_id",(self.date,))
        for w in options:
            period="morning" if row["start_time"]<"12:00" else "afternoon"
            if w["appliance"] not in row["specialization"].split(",") or w["preference"] not in ("any",period): continue
            newvid="WL-"+w["waiting_id"]
            reason="Freed compatible slot allocated to highest-priority waiting customer."
            self.q(c,"INSERT INTO visits(visit_id,customer_id,appliance,visit_date,slot_id,status,reason) VALUES (?,?,?,?,?,?,?)",(newvid,w["customer_id"],w["appliance"],self.date,slot,"WAITLIST_SCHEDULED",reason))
            self.q(c,"UPDATE waiting_list SET status='SCHEDULED' WHERE waiting_id=?",(w["waiting_id"],))
            self.q(c,"INSERT INTO final_schedule VALUES (?,?,?)",(newvid,slot,reason))
            return {"customer_id":w["customer_id"],"visit_id":newvid,"slot":row["start_time"],"reason":reason}
        return None

    def decide(self,vid,intent,details,forced=None):
        """Deterministic, transactional scheduling; LLM never writes SQL or books slots."""
        with self.tx() as c:
            v=self.rows(c,"SELECT v.*,c.do_not_call,s.start_time FROM visits v JOIN customers c ON c.customer_id=v.customer_id LEFT JOIN technician_slots s ON s.slot_id=v.slot_id WHERE v.visit_id=?",(vid,))[0]
            slot=v["slot_id"]; alternatives=[]; assigned=None; handoff=False
            if intent=="opt_out" or v["do_not_call"]:
                self.q(c,"UPDATE customers SET do_not_call=1 WHERE customer_id=?",(v["customer_id"],))
                status,reason="DO_NOT_CALL","Customer opted out; no further outbound calls. Existing booking remains unchanged."
                if v["status"] in ("CONFIRMED","RESCHEDULED","WAITLIST_SCHEDULED","CANCELLED"):
                    return dict(status=status,reason=reason,human_handoff=False,alternatives=[],waiting_assignment=None)
            elif v["status"]=="CANCELLED" and intent!="cancel":
                status,reason="CANCELLED","Visit is already cancelled; create a new booking through support."
            elif forced:
                status,reason=forced
                handoff=True
            elif intent=="cancel":
                status,reason="CANCELLED","Customer explicitly cancelled; release the reserved slot."
                self._set(c,vid,status,reason,None,details)
                assigned=self._fill(c,slot)
                return dict(status=status,reason=reason,human_handoff=False,alternatives=[],waiting_assignment=assigned)
            elif intent=="invalid":
                status,reason="INVALID_INPUT","Invalid selection; request 1, 2 or 3."
            elif intent=="no_answer":
                status,reason="NO_ANSWER","No response; hold booking pending follow-up."
            elif intent=="unavailable":
                status,reason="PENDING_RESCHEDULE","Customer is unavailable; request cancellation or a new slot."
            elif intent in ("confirm","reschedule"):
                want=details.get("preferred_time")
                if not details.get("problem") or not details.get("landmark") or not want:
                    status,reason="CLARIFICATION_REQUIRED","Missing or ambiguous problem, landmark or exact time."
                    handoff=True
                else:
                    options=self._available(c,v["appliance"],vid)
                    matched=[r for r in options if r["start_time"]==want]
                    if not matched:
                        status,reason="SLOT_UNAVAILABLE","Requested time is fully booked or outside working slots."
                        alternatives=sorted(set(r["start_time"] for r in options))
                    else:
                        pick=next((r for r in matched if r["slot_id"]==slot),matched[0])
                        new_slot=pick["slot_id"]
                        status="CONFIRMED" if new_slot==slot else "RESCHEDULED"
                        reason="Customer confirmed all details; reserved compatible slot." if new_slot==slot else "Customer requested available compatible slot; old slot released."
                        self._set(c,vid,status,reason,new_slot,details)
                        if slot and new_slot!=slot: assigned=self._fill(c,slot)
                        return dict(status=status,reason=reason,human_handoff=False,alternatives=[],waiting_assignment=assigned)
            else:
                status,reason="HUMAN_HANDOFF","Customer intention is unresolved."
                handoff=True
            # Pending/invalid/urgent states keep the slot reserved, but are not advertised as confirmed.
            self._set(c,vid,status,reason,slot,details)
            return dict(status=status,reason=reason,human_handoff=handoff,alternatives=alternatives,waiting_assignment=assigned)
    def close(self): self.conn.close()

class Logs:
    def __init__(self, uri="", database="voice_ai"):
        self.documents=[]; self.collection=None; self.client=None
        if uri:
            from pymongo import MongoClient
            self.client=MongoClient(uri,serverSelectionTimeoutMS=8000)
            self.client.admin.command("ping")
            self.collection=self.client[database]["call_logs"]
            self.collection.create_index("run_id",unique=True)
            self.collection.create_index("human_handoff")
    def save(self, doc):

        doc = json.loads(
            json.dumps(doc, ensure_ascii=False)
        )

        if self.collection is not None:

            self.collection.replace_one(
                {"run_id": doc["run_id"]},
                doc,
                upsert=True
            )

        else:

            self.documents = [
                d for d in self.documents
                if d["run_id"] != doc["run_id"]
            ] + [doc]


    def query(self,handoff=False,limit=100):
        if self.collection is not None:
            return list(self.collection.find({"human_handoff":True} if handoff else {},{"_id":0}).sort("created_at",-1).limit(limit))
        return [d for d in reversed(self.documents) if not handoff or d["human_handoff"]][:limit]
    def close(self):
        if self.client is not None: self.client.close()
