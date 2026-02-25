"""Orchestrator — coordinates the Dev → Review → QA pipeline."""

from __future__ import annotations

import time
from pathlib import Path

from agents import DeveloperAgent, ReviewerAgent, QAAgent
from config import Settings, settings as default_settings
from event_bus import EventBus
from models import (
    AgentEvent,
    AgentResult,
    EventType,
    PipelineResult,
    TaskState,
    TaskStatus,
)


class Orchestrator:
    """Runs the full development pipeline: Dev → Review → QA with feedback loops."""

    def __init__(self, event_bus: EventBus, config: Settings | None = None) -> None:
        self.config = config or default_settings
        self.event_bus = event_bus
        self.developer = DeveloperAgent(event_bus, self.config)
        self.reviewer = ReviewerAgent(event_bus, self.config)
        self.qa = QAAgent(event_bus, self.config)

    def _emit(self, event_type: EventType, data: dict) -> None:
        self.event_bus.emit(
            AgentEvent(agent_name="Orchestrator", event_type=event_type, data=data)
        )

    def run_pipeline(self, task_description: str) -> PipelineResult:
        """Execute the full pipeline for a task.

        Flow:
        1. Create workspace
        2. Developer writes code
        3. Reviewer reviews code → if NEEDS_CHANGES, loop back to Dev (max retries)
        4. QA writes and runs tests → if FAILED, loop back to Dev (max retries)
        5. Return compiled results
        """
        start_time = time.time()
        task = TaskState(description=task_description)

        # Create workspace
        workspace = Path(self.config.workspace_root) / task.task_id
        workspace.mkdir(parents=True, exist_ok=True)
        task.workspace_path = str(workspace)

        self._emit(EventType.PIPELINE_STARTED, {"task_id": task.task_id, "description": task_description})

        pipeline_result = PipelineResult(task=task)

        # --- Stage 1: Development ---
        task.status = TaskStatus.DEVELOPMENT
        self._emit(EventType.PIPELINE_STAGE, {"stage": "development", "attempt": 1})

        dev_result = self.developer.run(
            task=task_description,
            workspace=str(workspace),
        )
        pipeline_result.dev_result = dev_result

        if not dev_result.success:
            task.status = TaskStatus.FAILED
            self._emit(EventType.PIPELINE_FAILED, {"stage": "development", "error": dev_result.output_text[:200]})
            pipeline_result.total_duration_seconds = round(time.time() - start_time, 2)
            _accumulate_tokens(pipeline_result)
            return pipeline_result

        # --- Stage 2: Code Review (with retry loop) ---
        task.status = TaskStatus.REVIEW
        review_result: AgentResult | None = None

        for attempt in range(1, self.config.max_retries + 2):  # +2: 1 initial + max_retries
            self._emit(EventType.PIPELINE_STAGE, {"stage": "review", "attempt": attempt})

            review_result = self.reviewer.run(
                task=f"Review the code in the workspace. Original task: {task_description}",
                workspace=str(workspace),
            )
            pipeline_result.review_result = review_result

            if not review_result.success:
                break

            # Check if review approved
            if "APPROVED" in review_result.output_text.upper():
                break

            # Review says NEEDS_CHANGES — feed back to developer
            if attempt <= self.config.max_retries:
                self._emit(EventType.PIPELINE_STAGE, {"stage": "development", "attempt": attempt + 1, "reason": "review_feedback"})
                dev_result = self.developer.run(
                    task=task_description,
                    context=f"Code review feedback (fix these issues):\n\n{review_result.output_text}",
                    workspace=str(workspace),
                )
                pipeline_result.dev_result = dev_result

                if not dev_result.success:
                    task.status = TaskStatus.FAILED
                    self._emit(EventType.PIPELINE_FAILED, {"stage": "development_retry", "error": dev_result.output_text[:200]})
                    pipeline_result.total_duration_seconds = round(time.time() - start_time, 2)
                    _accumulate_tokens(pipeline_result)
                    return pipeline_result

        # --- Stage 3: QA Testing (with retry loop) ---
        task.status = TaskStatus.QA
        qa_result: AgentResult | None = None

        for attempt in range(1, self.config.max_retries + 2):
            self._emit(EventType.PIPELINE_STAGE, {"stage": "qa", "attempt": attempt})

            qa_result = self.qa.run(
                task=f"Write and run tests for the code in the workspace. Original task: {task_description}",
                workspace=str(workspace),
            )
            pipeline_result.qa_result = qa_result

            if not qa_result.success:
                break

            # Check if tests passed
            if "PASSED" in qa_result.output_text.upper():
                break

            # Tests failed — feed back to developer
            if attempt <= self.config.max_retries:
                self._emit(EventType.PIPELINE_STAGE, {"stage": "development", "attempt": attempt + 1, "reason": "test_failures"})
                dev_result = self.developer.run(
                    task=task_description,
                    context=f"Tests failed. Fix the code based on these test results:\n\n{qa_result.output_text}",
                    workspace=str(workspace),
                )
                pipeline_result.dev_result = dev_result

                if not dev_result.success:
                    task.status = TaskStatus.FAILED
                    self._emit(EventType.PIPELINE_FAILED, {"stage": "development_retry", "error": dev_result.output_text[:200]})
                    pipeline_result.total_duration_seconds = round(time.time() - start_time, 2)
                    _accumulate_tokens(pipeline_result)
                    return pipeline_result

        # --- Done ---
        task.status = TaskStatus.COMPLETED
        pipeline_result.total_duration_seconds = round(time.time() - start_time, 2)
        _accumulate_tokens(pipeline_result)

        self._emit(
            EventType.PIPELINE_COMPLETED,
            {
                "task_id": task.task_id,
                "total_input_tokens": pipeline_result.total_input_tokens,
                "total_output_tokens": pipeline_result.total_output_tokens,
                "duration": pipeline_result.total_duration_seconds,
            },
        )

        return pipeline_result


def _accumulate_tokens(result: PipelineResult) -> None:
    """Sum token usage across all agent results."""
    for r in (result.dev_result, result.review_result, result.qa_result):
        if r:
            result.total_input_tokens += r.input_tokens
            result.total_output_tokens += r.output_tokens
