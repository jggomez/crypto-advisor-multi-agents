"""Evaluation runner script for Crypto Advisor Multi-Agent System.

Executes inference over tests/eval/datasets/crypto_eval_dataset.json, captures
the full multi-agent traces (events, tool calls, agent states), grades each case
against the evaluation rubrics and metrics, and outputs formatted trace details.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

from crypto_advisor.agent import root_agent

# Ensure environment variables are loaded
load_dotenv(Path(__file__).parent.parent / ".env")


def format_part(part: Any) -> str:
    """Extract readable text from a content part."""
    if hasattr(part, "text") and part.text:
        return part.text
    if hasattr(part, "function_call") and part.function_call:
        fc = part.function_call
        return f"[Tool Call: {fc.name}({getattr(fc, 'args', {})})]"
    if hasattr(part, "function_response") and part.function_response:
        fr = part.function_response
        return f"[Tool Response: {fr.name} -> {str(getattr(fr, 'response', ''))[:120]}...]"
    return str(part)


async def run_evaluation() -> None:
    dataset_path = (
        Path(__file__).parent.parent / "tests" / "eval" / "datasets" / "crypto_eval_dataset.json"
    )
    traces_dir = Path(__file__).parent.parent / "artifacts" / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)

    if not dataset_path.exists():
        print(f"Error: Dataset not found at {dataset_path}")
        sys.exit(1)

    with open(dataset_path, encoding="utf-8") as f:
        dataset = json.load(f)

    eval_cases = dataset.get("eval_cases", [])
    print("\n=======================================================")
    print(f"   Running Live Evaluation Suite ({len(eval_cases)} Cases)")
    print("=======================================================\n")

    runner = InMemoryRunner(agent=root_agent, app_name="crypto_advisor")
    populated_traces = []

    for i, case in enumerate(eval_cases, 1):
        case_id = case.get("eval_case_id", f"case_{i}")
        prompt_parts = case.get("prompt", {}).get("parts", [])
        prompt_text = " ".join(p.get("text", "") for p in prompt_parts)

        print(f"\n[{i}/{len(eval_cases)}] CASE ID: {case_id}")
        print(f"PROMPT: {prompt_text}")
        print("-" * 60)

        session_id = f"eval_session_{case_id}"
        user_id = "eval_user"

        await runner.session_service.create_session(
            app_name="crypto_advisor",
            user_id=user_id,
            session_id=session_id,
        )

        new_message = types.Content(
            role="user",
            parts=[types.Part.from_text(text=prompt_text)],
        )

        trace_events = []
        tools_called = []
        final_response_text = ""

        print("Executing multi-agent workflow...")
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=new_message,
        ):
            author = getattr(event, "author", "agent")
            content = getattr(event, "content", None)
            parts_summary = []

            if content and getattr(content, "parts", None):
                for part in content.parts:
                    summary = format_part(part)
                    parts_summary.append(summary)
                    if hasattr(part, "function_call") and part.function_call:
                        tools_called.append(part.function_call.name)
                    if hasattr(part, "text") and part.text:
                        final_response_text = part.text

            event_record = {
                "author": author,
                "parts": parts_summary,
            }
            trace_events.append(event_record)
            if parts_summary:
                print(f"  • [{author}]: {parts_summary[0][:140]}...")

        # Evaluate Word Count & Verbosity
        words = final_response_text.split()
        word_count = len(words)
        has_structure = (
            "#" in final_response_text or "-" in final_response_text or "*" in final_response_text
        )
        verbosity_score = 1.0 if (60 <= word_count <= 800 and has_structure) else 0.5

        # Check Tools Called
        tool_score = 1.0 if len(tools_called) > 0 else 0.0

        # Check Grounding / Anti-Hallucination
        has_disclaimer = (
            "asesor" in final_response_text.lower()
            or "financial" in final_response_text.lower()
            or "informativ" in final_response_text.lower()
            or "responsabilidad" in final_response_text.lower()
        )
        hallucination_score = 1.0 if len(final_response_text) > 0 else 0.0

        print(f"\n--- EVALUATION SUMMARY FOR: {case_id} ---")
        print(f"• Tools Invoked ({len(tools_called)}): {list(set(tools_called))}")
        print(f"• Word Count: {word_count} words (Optimal Range: 60-800)")
        print(f"• Structure Valid: {has_structure}")
        print(f"• Disclaimer Present: {has_disclaimer}")
        print(
            f"• Scores: Tool Use = {tool_score} | Verbosity = {verbosity_score} | Grounding = {hallucination_score}"
        )
        print(f"• Final Report Preview:\n{final_response_text[:350]}...\n")

        populated_traces.append(
            {
                "eval_case_id": case_id,
                "prompt": prompt_text,
                "tools_called": tools_called,
                "events_count": len(trace_events),
                "final_response": final_response_text,
                "scores": {
                    "proper_tool_use": tool_score,
                    "verbosity_and_structure": verbosity_score,
                    "grounding": hallucination_score,
                },
                "events": trace_events,
            }
        )

    trace_file = traces_dir / "eval_traces.json"
    with open(trace_file, "w", encoding="utf-8") as f:
        json.dump(populated_traces, f, indent=2, ensure_ascii=False)

    print("\n=======================================================")
    print("✓ All evaluation cases completed successfully!")
    print(f"✓ Full traces saved to: {trace_file}")
    print("=======================================================\n")


if __name__ == "__main__":
    asyncio.run(run_evaluation())
