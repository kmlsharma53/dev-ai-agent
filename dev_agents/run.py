#!/usr/bin/env python3.10
"""CLI entry point for the multi-agent development pipeline."""

import sys
import time

# Ensure unbuffered output for background execution
sys.stdout.reconfigure(line_buffering=True)

from config import settings
from event_bus import EventBus
from models import EventType
from orchestrator import Orchestrator


def print_event(event):
    """Console logger for pipeline events."""
    prefix = {
        EventType.PIPELINE_STARTED: "\n>>> PIPELINE STARTED",
        EventType.PIPELINE_STAGE: "  >>> STAGE",
        EventType.PIPELINE_COMPLETED: "\n>>> PIPELINE COMPLETED",
        EventType.PIPELINE_FAILED: "\n>>> PIPELINE FAILED",
        EventType.AGENT_STARTED: f"  [{event.agent_name}] Started",
        EventType.TOOL_USE: f"  [{event.agent_name}] Tool: {event.data.get('tool', '?')}",
        EventType.TOOL_RESULT: f"  [{event.agent_name}] Result: {event.data.get('result_preview', '')[:80]}",
        EventType.AGENT_COMPLETED: f"  [{event.agent_name}] Completed",
        EventType.AGENT_ERROR: f"  [{event.agent_name}] ERROR: {event.data.get('error', '')}",
    }.get(event.event_type)

    if prefix:
        extra = ""
        if event.event_type == EventType.PIPELINE_STAGE:
            extra = f" {event.data.get('stage', '')} (attempt {event.data.get('attempt', 1)})"
            if event.data.get("reason"):
                extra += f" [{event.data['reason']}]"
        elif event.event_type == EventType.PIPELINE_COMPLETED:
            extra = (
                f" | Input tokens: {event.data.get('total_input_tokens', 0):,}"
                f" | Output tokens: {event.data.get('total_output_tokens', 0):,}"
                f" | Duration: {event.data.get('duration', 0)}s"
            )
        print(f"{prefix}{extra}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python run.py \"<task description>\"")
        print()
        print("Example:")
        print('  python run.py "Create a Python function that implements binary search"')
        sys.exit(1)

    task = " ".join(sys.argv[1:])
    event_bus = EventBus()
    event_bus.subscribe(print_event)

    # Start dashboard server
    from dashboard.app import start_dashboard
    start_dashboard(event_bus)
    dashboard_url = f"http://{settings.dashboard_host}:{settings.dashboard_port}"

    print("=" * 60)
    print("  Multi-Agent Development Pipeline")
    print(f"  Dashboard: {dashboard_url}")
    print(f"  Model: {settings.model}")
    print("=" * 60)
    print(f"\nTask: {task}\n")

    orchestrator = Orchestrator(event_bus)
    result = orchestrator.run_pipeline(task)

    # Print final report
    print("\n" + "=" * 60)
    print("  PIPELINE REPORT")
    print("=" * 60)
    print(f"  Status: {result.task.status.value.upper()}")
    print(f"  Workspace: {result.task.workspace_path}")
    print(f"  Total input tokens: {result.total_input_tokens:,}")
    print(f"  Total output tokens: {result.total_output_tokens:,}")
    print(f"  Duration: {result.total_duration_seconds}s")

    if result.dev_result:
        print(f"\n--- Developer ---")
        print(f"  Files: {', '.join(result.dev_result.files_modified) or 'none'}")
        print(f"  Tokens: {result.dev_result.input_tokens:,} in / {result.dev_result.output_tokens:,} out")

    if result.review_result:
        print(f"\n--- Reviewer ---")
        approved = "APPROVED" in result.review_result.output_text.upper()
        print(f"  Status: {'Approved' if approved else 'Needs Changes'}")
        print(f"  Tokens: {result.review_result.input_tokens:,} in / {result.review_result.output_tokens:,} out")

    if result.qa_result:
        print(f"\n--- QA ---")
        passed = "PASSED" in result.qa_result.output_text.upper()
        print(f"  Tests: {'Passed' if passed else 'Failed'}")
        print(f"  Tokens: {result.qa_result.input_tokens:,} in / {result.qa_result.output_tokens:,} out")

    print(f"\n  Dashboard still running at {dashboard_url}")
    print("  Press Ctrl+C to exit.\n")

    # Keep alive for dashboard
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down.")


if __name__ == "__main__":
    main()
