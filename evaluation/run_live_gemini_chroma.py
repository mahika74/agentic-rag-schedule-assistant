#!/usr/bin/env python3
"""Live, isolated Gemini + Chroma evaluation for Agentic RAG Schedule Assistant.

Requires GOOGLE_API_KEY (or a root .env file). Uses the repository's actual
LangGraph agent, Gemini chat model, Gemini embeddings, Chroma vector store and
schedule tools. All event mutations take place in a temporary synthetic
schedule and a temporary Chroma collection; the deployed app's data is not used.

Run from the repository root:
    python evaluation/run_live_gemini_chroma.py
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
import uuid
from datetime import date, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

API_KEY_PRESENT = bool(os.getenv("GOOGLE_API_KEY") or os.getenv("GOOGLE_GENAI_API_KEY"))
if not API_KEY_PRESENT:
    print(
        "ERROR: No Gemini API key found. Set GOOGLE_API_KEY in your local "
        "environment or in the repository-root .env file. Do not commit .env.",
        file=sys.stderr,
    )
    raise SystemExit(2)

try:
    from langchain_core.messages import HumanMessage
    from langchain_chroma import Chroma
    import agent
    import rag
    import tools
except Exception as exc:
    print(
        f"ERROR: Could not import the project integration: {type(exc).__name__}: {exc}",
        file=sys.stderr,
    )
    raise SystemExit(3)


MODEL_NAME = "gemini-3.5-flash-lite"
TOP_K = 5


def make_event(
    event_id: str,
    title: str,
    description: str,
    event_type: str,
    offset_days: int,
    start: str,
    end: str,
    location: str,
) -> dict[str, str]:
    return {
        "id": event_id,
        "title": title,
        "description": description,
        "event_type": event_type,
        "date": (date.today() + timedelta(days=offset_days)).isoformat(),
        "start_time": start,
        "end_time": end,
        "location": location,
        "status": "scheduled",
    }


def build_fixture() -> list[dict[str, str]]:
    return [
        make_event(
            "eval_budget_review",
            "Quarterly Finance Budget Review",
            "Review department expenses, quarterly budget allocations, "
            "financial forecasts and spending with the finance team.",
            "meeting", 2, "09:00", "10:00", "Finance Room",
        ),
        make_event(
            "eval_dental_checkup",
            "Annual Dental Check-up",
            "Routine annual dental examination and oral health consultation.",
            "appointment", 3, "11:00", "12:00", "City Dental Clinic",
        ),
        make_event(
            "eval_robotics_workshop",
            "ROS 2 Robotic Arm Workshop",
            "Hands-on robotic manipulation workshop covering ROS 2, "
            "YOLOv8 visual perception and a robot arm.",
            "workshop", 4, "10:00", "13:00", "Robotics Lab",
        ),
        make_event(
            "eval_project_deadline",
            "Final Project Documentation Submission",
            "Deadline to submit the final technical project documentation "
            "and implementation report through the course portal.",
            "deadline", 5, "16:00", "16:30", "Course Portal",
        ),
        make_event(
            "eval_langgraph_lab",
            "LangGraph Agent Tool-calling Practice",
            "Practical lab on LangGraph state graphs, agent tool routing, "
            "function calling and agentic AI workflows.",
            "workshop", 6, "14:00", "16:00", "Computer Lab",
        ),
        make_event(
            "eval_design_review",
            "Design Review Meeting",
            "Review the application design and implementation plan with "
            "the product engineering team.",
            "meeting", 2, "10:00", "11:00", "Project Room",
        ),
        make_event(
            "eval_security_audit",
            "Security Audit Workshop",
            "Workshop reviewing application security controls, access "
            "management and vulnerability assessment.",
            "workshop", 7, "15:00", "16:00", "Seminar Hall",
        ),
    ]


def normalize_content(value: Any) -> str:
    if isinstance(value, str):
        return value
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except Exception:
        return str(value)


def extract_trace(messages: list[Any]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    calls: list[dict[str, Any]] = []
    outputs: list[dict[str, str]] = []

    for message in messages:
        for call in (getattr(message, "tool_calls", None) or []):
            args = call.get("args") or {}
            calls.append({
                "name": call.get("name"),
                "args": args if isinstance(args, dict) else {},
            })

        if getattr(message, "type", "") == "tool":
            outputs.append({
                "name": getattr(message, "name", "") or "",
                "content": normalize_content(getattr(message, "content", "")),
            })

    return calls, outputs


def invoke_case(case: dict[str, Any]) -> dict[str, Any]:
    start = time.perf_counter()
    result = agent.schedule_agent.invoke(
        {"messages": [HumanMessage(content=case["prompt"])]},
        config={"recursion_limit": 10},
    )
    elapsed = time.perf_counter() - start

    messages = result.get("messages", [])
    calls, outputs = extract_trace(messages)

    expected_tool = case["expected_tool"]
    matching_calls = [call for call in calls if call["name"] == expected_tool]
    correct_action = True

    if case.get("expected_action"):
        correct_action = any(
            str(call["args"].get("action", "")).upper() == case["expected_action"]
            for call in matching_calls
        )

    selection_ok = bool(matching_calls) and correct_action

    retrieval_hit = None
    if case.get("expected_event_id"):
        retrieval_text = "\n".join(
            item["content"]
            for item in outputs
            if item["name"] == "get_schedule"
        )
        retrieval_hit = case["expected_event_id"] in retrieval_text

    mutation_ok = None
    if case.get("mutation") == "add":
        expected_event = case["expected_event"]
        target = next(
            (
                event for event in tools.schedule_data
                if event["title"] == expected_event["title"]
            ),
            None,
        )
        mutation_ok = bool(
            target
            and all(
                target[field] == value
                for field, value in expected_event.items()
            )
        )
    elif case.get("mutation") == "update":
        target = next(
            (event for event in tools.schedule_data if event["id"] == "eval_design_review"),
            None,
        )
        mutation_ok = bool(
            target
            and target["start_time"] == "11:30"
            and target["end_time"] == "12:30"
        )
    elif case.get("mutation") == "delete":
        mutation_ok = not any(
            event["id"] == "eval_security_audit"
            for event in tools.schedule_data
        )

    final_message = messages[-1] if messages else None
    final_answer = normalize_content(getattr(final_message, "content", "")) if final_message else ""

    return {
        "case": case["name"],
        "expected_tool": expected_tool,
        "expected_action": case.get("expected_action"),
        "tool_calls": calls,
        "tool_selection_correct": selection_ok,
        "expected_event_id": case.get("expected_event_id"),
        "expected_event": case.get("expected_event"),
        "retrieval_hit_at_5": retrieval_hit,
        "mutation": case.get("mutation"),
        "mutation_succeeded": mutation_ok,
        "elapsed_seconds": round(elapsed, 3),
        "final_answer": final_answer[:1200],
        "tool_outputs": outputs,
    }


def main() -> int:
    fixture = build_fixture()
    collection_name = "agentic_live_eval_" + uuid.uuid4().hex[:12]
    vectorstore = None
    report_path = ROOT / "evaluation" / "live_gemini_chroma_results.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)

    started_at = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    cases = [
        {
            "name": "retrieve_finance_budget_review",
            "prompt": "Find the scheduled event about reviewing department expenses, quarterly budget allocations and financial forecasts with the finance team.",
            "expected_tool": "get_schedule",
            "expected_event_id": "eval_budget_review",
        },
        {
            "name": "retrieve_annual_dental_checkup",
            "prompt": "Where is my routine annual dental examination and oral health check-up scheduled?",
            "expected_tool": "get_schedule",
            "expected_event_id": "eval_dental_checkup",
        },
        {
            "name": "retrieve_ros2_robotics_workshop",
            "prompt": "Look up the hands-on session about robotic manipulation, ROS 2 and YOLO visual perception.",
            "expected_tool": "get_schedule",
            "expected_event_id": "eval_robotics_workshop",
        },
        {
            "name": "retrieve_project_documentation_deadline",
            "prompt": "Find the deadline for submitting the final technical project documentation and implementation report.",
            "expected_tool": "get_schedule",
            "expected_event_id": "eval_project_deadline",
        },
        {
            "name": "retrieve_langgraph_tool_calling_lab",
            "prompt": "Show me the practical lab about LangGraph state graphs, agent tool routing and function calling.",
            "expected_tool": "get_schedule",
            "expected_event_id": "eval_langgraph_lab",
        },
        {
            "name": "add_resume_review_session",
            "prompt": (
                f"Add a one-hour meeting titled Resume Review Session on "
                f"{(date.today() + timedelta(days=8)).isoformat()} from "
                f"13:00 to 14:00 at Online. The description is to review "
                f"the updated AI/ML resume."
            ),
            "expected_tool": "update_schedule",
            "expected_action": "ADD",
            "expected_event": {
                "title": "Resume Review Session",
                "date": (date.today() + timedelta(days=8)).isoformat(),
                "start_time": "13:00",
                "end_time": "14:00",
            },
            "mutation": "add",
        },
        {
            "name": "update_design_review_time",
            "prompt": (
                f"Move the Design Review Meeting scheduled for "
                f"{(date.today() + timedelta(days=2)).isoformat()} from "
                f"10:00-11:00 to 11:30-12:30. Keep the same date and location."
            ),
            "expected_tool": "update_schedule",
            "expected_action": "UPDATE",
            "mutation": "update",
        },
        {
            "name": "delete_security_audit_workshop",
            "prompt": (
                f"Delete the Security Audit Workshop scheduled for "
                f"{(date.today() + timedelta(days=7)).isoformat()}."
            ),
            "expected_tool": "update_schedule",
            "expected_action": "DELETE",
            "mutation": "delete",
        },
    ]

    try:
        vectorstore = Chroma(
            collection_name=collection_name,
            embedding_function=rag.embeddings,
        )
        documents = [rag.event_to_document(event) for event in fixture]
        metadatas = [
            {
                "event_id": event["id"],
                "title": event["title"],
                "event_type": event["event_type"],
                "date": event["date"],
                "start_time": event["start_time"],
                "end_time": event["end_time"],
                "location": event["location"],
                "status": event["status"],
            }
            for event in fixture
        ]
        vectorstore.add_texts(
            texts=documents,
            metadatas=metadatas,
            ids=[event["id"] for event in fixture],
        )

        # The real tools and LangGraph agent use these module-level references.
        tools.schedule_data = fixture
        tools.vectorstore = vectorstore

        case_results: list[dict[str, Any]] = []
        for index, case in enumerate(cases, start=1):
            print(f"[{index}/{len(cases)}] {case['name']} ...", flush=True)
            try:
                outcome = invoke_case(case)
                outcome["error"] = None
            except Exception as exc:
                outcome = {
                    "case": case["name"],
                    "expected_tool": case["expected_tool"],
                    "expected_action": case.get("expected_action"),
                    "tool_calls": [],
                    "tool_selection_correct": False,
                    "expected_event_id": case.get("expected_event_id"),
                    "retrieval_hit_at_5": False if case.get("expected_event_id") else None,
                    "mutation": case.get("mutation"),
                    "mutation_succeeded": False if case.get("mutation") else None,
                    "elapsed_seconds": None,
                    "final_answer": "",
                    "tool_outputs": [],
                    "error": f"{type(exc).__name__}: {exc}",
                }
            case_results.append(outcome)
            print(
                f"    tool={outcome['tool_selection_correct']}, "
                f"retrieval={outcome['retrieval_hit_at_5']}, "
                f"mutation={outcome['mutation_succeeded']}, "
                f"elapsed={outcome['elapsed_seconds']}",
                flush=True,
            )

        tool_correct = sum(bool(row["tool_selection_correct"]) for row in case_results)
        retrieval_rows = [row for row in case_results if row["expected_event_id"]]
        retrieval_hits = sum(bool(row["retrieval_hit_at_5"]) for row in retrieval_rows)
        mutation_rows = [row for row in case_results if row["mutation"]]
        mutation_success = sum(bool(row["mutation_succeeded"]) for row in mutation_rows)
        durations = [row["elapsed_seconds"] for row in case_results if row["elapsed_seconds"] is not None]
        sorted_durations = sorted(durations)
        p95 = (
            sorted_durations[max(0, int(0.95 * len(sorted_durations) + 0.999999) - 1)]
            if sorted_durations else None
        )

        report = {
            "evaluation": "Live Gemini + Chroma isolated integration evaluation",
            "started_at": started_at,
            "completed_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "repository": "https://github.com/mahika74/agentic-rag-schedule-assistant",
            "model": MODEL_NAME,
            "embedding_model": "gemini-embedding-001",
            "retrieval_top_k": TOP_K,
            "test_schedule": "Temporary synthetic seven-event fixture; no deployed schedule data used.",
            "summary": {
                "total_cases": len(case_results),
                "tool_selection_correct": tool_correct,
                "tool_selection_accuracy_pct": round(tool_correct / len(case_results) * 100, 2),
                "retrieval_cases": len(retrieval_rows),
                "retrieval_hits_at_5": retrieval_hits,
                "retrieval_hit_at_5_pct": round(retrieval_hits / len(retrieval_rows) * 100, 2) if retrieval_rows else None,
                "mutation_cases": len(mutation_rows),
                "mutations_succeeded": mutation_success,
                "mutation_success_pct": round(mutation_success / len(mutation_rows) * 100, 2) if mutation_rows else None,
                "mean_end_to_end_latency_seconds": round(statistics.mean(durations), 3) if durations else None,
                "median_end_to_end_latency_seconds": round(statistics.median(durations), 3) if durations else None,
                "p95_end_to_end_latency_seconds": round(p95, 3) if p95 is not None else None,
            },
            "limitations": [
                "Eight cases form a small smoke-test benchmark, not a statistically conclusive production evaluation.",
                "Retrieval Hit@5 is measured from actual Chroma tool output against the expected fixture event ID; it is not a complete precision/recall study.",
                "Tool-selection accuracy measures whether the expected tool/action was invoked for each scripted prompt; it does not measure general natural-language intent accuracy.",
                "Latency is local end-to-end Gemini + embedding + tool execution time and varies with network, model load and API quota.",
                "All ADD/UPDATE/DELETE operations run only against the temporary in-memory fixture and temporary Chroma collection.",
            ],
            "cases": case_results,
        }

        report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print("\nLIVE EVALUATION SUMMARY")
        print(json.dumps(report["summary"], indent=2))
        print(f"\nReport saved to: {report_path}")
        return 0 if all(
            row["tool_selection_correct"]
            and (row["retrieval_hit_at_5"] is not False)
            and (row["mutation_succeeded"] is not False)
            and not row["error"]
            for row in case_results
        ) else 1

    finally:
        if vectorstore is not None:
            try:
                vectorstore.delete_collection()
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
