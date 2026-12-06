#!/usr/bin/env python3
"""Offline deterministic tests for the repository's schedule-tool layer.

This imports the repository's actual tools.py. Only LangChain's @tool decorator
and the Chroma sync boundary are stubbed; this script does not call Gemini or
claim to measure the quality of real vector embeddings.
"""
from __future__ import annotations
import json, math, statistics, sys, time, types
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Import-only stubs; the functions under test come from the real tools.py.
lc = types.ModuleType("langchain_core")
lc_tools = types.ModuleType("langchain_core.tools")
lc_tools.tool = lambda fn: fn
lc.tools = lc_tools
sys.modules["langchain_core"] = lc
sys.modules["langchain_core.tools"] = lc_tools

rag = types.ModuleType("rag")
def sync_event_to_chroma(store, event):
    store.upsert(event)
rag.sync_event_to_chroma = sync_event_to_chroma
sys.modules["rag"] = rag

import tools

class Document:
    def __init__(self, text, metadata=None):
        self.page_content, self.metadata = text, metadata or {}

def event_doc(e):
    return (f"Event ID: {e['id']}. Title: {e['title']}. Date: {e['date']}. "
            f"Time: {e['start_time']}-{e['end_time']}. {e['description']}")

class FakeVectorStore:
    """Controlled test double, not a replacement for Chroma semantic search."""
    def __init__(self, events):
        self.docs = [Document(event_doc(e), {"event_id": e["id"]}) for e in events]
        self.last_query, self.last_k = None, None
        self.deleted_ids, self.upserted_ids = [], []
    def similarity_search(self, query, k=5):
        self.last_query, self.last_k = query, k
        return self.docs[:k]
    def upsert(self, event):
        self.upserted_ids.append(event["id"])
        self.docs = [d for d in self.docs if d.metadata.get("event_id") != event["id"]]
        self.docs.append(Document(event_doc(event), {"event_id": event["id"]}))
    def delete(self, ids):
        self.deleted_ids.extend(ids)
        self.docs = [d for d in self.docs if d.metadata.get("event_id") not in ids]

def fresh():
    today = date.today()
    data = [
        {"id":"evt_today_meeting","title":"Project Team Meeting","description":"Discuss project progress.","event_type":"meeting","date":today.isoformat(),"start_time":"14:00","end_time":"15:00","location":"Online","status":"scheduled"},
        {"id":"evt_tomorrow_class","title":"Machine Learning Class","description":"Scheduled ML lecture.","event_type":"class","date":(today+timedelta(days=1)).isoformat(),"start_time":"10:00","end_time":"12:00","location":"Room 302","status":"scheduled"},
        {"id":"evt_tomorrow_appointment","title":"Doctor Appointment","description":"Routine appointment.","event_type":"appointment","date":(today+timedelta(days=1)).isoformat(),"start_time":"15:00","end_time":"16:00","location":"Clinic","status":"scheduled"},
        {"id":"evt_day3_workshop","title":"LangGraph Workshop","description":"Tool calling workshop.","event_type":"workshop","date":(today+timedelta(days=3)).isoformat(),"start_time":"10:00","end_time":"13:00","location":"Lab","status":"scheduled"},
    ]
    store = FakeVectorStore(data)
    tools.schedule_data, tools.vectorstore = data, store
    tools.sync_event_to_chroma = sync_event_to_chroma
    return data, store

def checks():
    def c1(d,s):
        o=tools.get_schedule_logic("What is scheduled today?",d,s)
        return "Project Team Meeting" in o, o[:140]
    def c2(d,s):
        o=tools.get_schedule_logic("What do I have tomorrow morning?",d,s)
        return "Machine Learning Class" in o and "Doctor Appointment" not in o, o[:140]
    def c3(d,s):
        o=tools.get_schedule_logic("Am I free today morning?",d,s)
        return "You are free" in o, o
    def c4(d,s):
        o=tools.get_schedule_logic("What do I have today evening?",d,s)
        return "No events found" in o, o
    def c5(d,s):
        o=tools.get_schedule_logic("Find the LangGraph workshop",d,s)
        return s.last_k==5 and s.last_query=="Find the LangGraph workshop" and bool(o), "similarity_search(k=5) handoff contract only; fake results"
    def c6(d,s):
        expected=(date.today()+timedelta(days=2)).isoformat()
        actual=tools.resolve_date_from_query("day after tomorrow")
        return actual==expected, f"expected={expected}; actual={actual}"
    def c7(d,s):
        before=len(d); day=(date.today()+timedelta(days=2)).isoformat()
        o=tools.add_schedule_event("Evaluation Review","Review results.","meeting",day,"19:00","20:00","Online")
        return "Event added successfully" in o and len(d)==before+1 and len(s.upserted_ids)==1, o[:120]
    def c8(d,s):
        before=len(d)
        o=tools.add_schedule_event("Conflict","Overlap.","meeting",date.today().isoformat(),"14:30","15:30","Online")
        return "Schedule conflict detected" in o and len(d)==before, o[:120]
    def c9(d,s):
        o=tools.update_schedule(action="ADD",event_date=(date.today()+timedelta(days=2)).isoformat(),start_time="19:00")
        return o=="ADD requires a title.", o
    def c10(d,s):
        o=tools.add_schedule_event("Bad date","x","meeting","2026-02-30","19:00","20:00","Online")
        return "Invalid date" in o, o
    def c11(d,s):
        o=tools.add_schedule_event("Bad time","x","meeting",(date.today()+timedelta(days=2)).isoformat(),"25:00","26:00","Online")
        return "Invalid start time" in o, o
    def c12(d,s):
        o=tools.add_schedule_event("Bad range","x","meeting",(date.today()+timedelta(days=2)).isoformat(),"20:00","19:00","Online")
        return "Start time must be earlier" in o, o
    def c13(d,s):
        o=tools.update_schedule(action="UPDATE",event_id="evt_today_meeting",title="Updated Meeting",location="Room 10")
        e=next(x for x in d if x["id"]=="evt_today_meeting")
        return "Event updated successfully" in o and e["title"]=="Updated Meeting" and e["location"]=="Room 10", o[:120]
    def c14(d,s):
        before=dict(next(x for x in d if x["id"]=="evt_today_meeting"))
        o=tools.update_schedule(action="UPDATE",event_id="evt_today_meeting",event_date=(date.today()+timedelta(days=1)).isoformat(),start_time="15:30",end_time="16:30")
        after=next(x for x in d if x["id"]=="evt_today_meeting")
        return "Schedule conflict detected" in o and after==before, o[:140]
    def c15(d,s):
        before=dict(next(x for x in d if x["id"]=="evt_today_meeting"))
        o=tools.update_schedule(action="UPDATE",event_id="evt_today_meeting",event_date=(date.today()+timedelta(days=4)).isoformat(),start_time="25:00")
        after=next(x for x in d if x["id"]=="evt_today_meeting")
        return "Invalid start time" in o and after==before, o[:140]
    def c16(d,s):
        o=tools.update_schedule(action="DELETE",event_id="evt_today_meeting")
        return "Event deleted successfully" in o and not any(x["id"]=="evt_today_meeting" for x in d) and "evt_today_meeting" in s.deleted_ids, o[:120]
    def c17(d,s):
        o=tools.update_schedule(action="UPDATE",event_id="missing_event",title="Nothing")
        return "No event found" in o, o
    def c18(d,s):
        o=tools.update_schedule(action="DELETE",event_id="missing_event")
        return "No event found" in o, o
    def c19(d,s):
        o=tools.update_schedule(action="UPDATE",title="No selector")
        return "requires either event_id or query" in o, o
    def c20(d,s):
        o=tools.update_schedule(action="MOVE")
        return "Invalid action" in o, o
    def c21(d,s):
        o=tools.update_schedule(action="DELETE",query="Project Team Meeting")
        return "Event deleted successfully" in o and not any(x["id"]=="evt_today_meeting" for x in d) and s.last_k==5, o[:120]
    def c22(d,s):
        first, second = d[2], d[0]
        s.docs = [
            Document(event_doc(first), {"event_id": first["id"]}),
            Document(event_doc(second), {"event_id": second["id"]})
        ]
        found = tools.find_event_by_query("ambiguous meeting", s, d)
        return found is not None and found["id"] == first["id"], f"selected={found['id'] if found else None}; expected={first['id']}"
    def c23(d,s):
        item = next(x for x in d if x["id"] == "evt_today_meeting")
        item["status"] = "completed"
        out = tools.update_schedule(action="UPDATE", event_id="evt_today_meeting", title="Reviewed Meeting")
        return "Event updated successfully" in out and item["status"] == "completed", f"status={item['status']}"
    names = [
        "today_schedule_retrieval","tomorrow_morning_filter","free_time_response",
        "empty_time_window","semantic_retrieval_handoff_contract","day_after_tomorrow_date_resolution",
        "add_valid_event","add_overlap_conflict_rejected","add_missing_title_validation",
        "add_invalid_date_validation","add_invalid_time_validation","add_time_order_validation",
        "update_event_by_id","update_overlap_conflict_rejected_atomically","invalid_update_is_atomic",
        "delete_event_by_id","update_unknown_event_rejected","delete_unknown_event_rejected",
        "update_missing_selector_validation","invalid_action_validation","delete_by_query_selection_contract",
        "query_resolution_preserves_vector_rank","update_preserves_existing_status"
    ]
    return list(zip(names,[c1,c2,c3,c4,c5,c6,c7,c8,c9,c10,c11,c12,c13,c14,c15,c16,c17,c18,c19,c20,c21,c22,c23]))

def main():
    rows=[]
    for name, fn in checks():
        data, store = fresh()
        t0=time.perf_counter()
        try:
            ok, detail = fn(data, store)
            error=""
        except Exception as exc:
            ok, detail, error = False, "", f"{type(exc).__name__}: {exc}"
        elapsed=(time.perf_counter()-t0)*1000
        rows.append({"case":name,"passed":bool(ok),"elapsed_ms":round(elapsed,4),"details":str(detail),"error":error})
        print(("PASS" if ok else "FAIL"), name, (detail if not ok else ""))
    passed=sum(r["passed"] for r in rows)
    times=sorted(r["elapsed_ms"] for r in rows)
    p95=times[max(0, math.ceil(0.95*len(times))-1)] if times else None
    result={
        "evaluation":"Offline deterministic schedule-tool tests",
        "source_repository":"https://github.com/mahika74/agentic-rag-schedule-assistant",
        "source_tools_blob_before_patch":"b24836de7441838481942107c5d7cc2d0193fbff",
        "test_cases":len(rows),"passed":passed,"failed":len(rows)-passed,
        "deterministic_tool_case_pass_rate_pct":round(passed/len(rows)*100,2),
        "median_local_tool_execution_ms":round(statistics.median(times),4) if times else None,
        "p95_local_tool_execution_ms":round(p95,4) if p95 is not None else None,
        "scope_limitations":[
            "No GOOGLE_API_KEY was configured; live Gemini inference and LLM tool-selection accuracy were not measured.",
            "LangChain @tool and Chroma synchronization were stubbed for offline execution.",
            "The similarity_search call contract was checked with a controlled fake store; actual Chroma/Gemini embedding Recall@K was not measured.",
            "Timings are local deterministic tool-function timings, not deployed API or Gemini end-to-end latency."
        ],
        "cases":rows
    }
    out=Path(__file__).with_name("offline_evaluation_results.json")
    out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(f"\n{passed}/{len(rows)} passed ({result['deterministic_tool_case_pass_rate_pct']}%).")
    print(f"Median {result['median_local_tool_execution_ms']} ms; p95 {result['p95_local_tool_execution_ms']} ms.")
    print(f"Report written to {out}")
    return 0 if passed==len(rows) else 1

if __name__=="__main__":
    raise SystemExit(main())
