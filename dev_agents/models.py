"""Shared data models for the multi-agent system."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class EventType(str, Enum):
    AGENT_STARTED = "agent_started"
    AGENT_THINKING = "agent_thinking"
    TOOL_USE = "tool_use"
    TOOL_RESULT = "tool_result"
    AGENT_RESPONSE = "agent_response"
    AGENT_COMPLETED = "agent_completed"
    AGENT_ERROR = "agent_error"
    PIPELINE_STARTED = "pipeline_started"
    PIPELINE_STAGE = "pipeline_stage"
    PIPELINE_COMPLETED = "pipeline_completed"
    PIPELINE_FAILED = "pipeline_failed"


class AgentEvent(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    agent_name: str
    event_type: EventType
    data: dict[str, Any] = Field(default_factory=dict)
    input_tokens: int = 0
    output_tokens: int = 0


class TaskStatus(str, Enum):
    PENDING = "pending"
    DEVELOPMENT = "development"
    REVIEW = "review"
    QA = "qa"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskState(BaseModel):
    task_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:8])
    description: str
    status: TaskStatus = TaskStatus.PENDING
    workspace_path: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentResult(BaseModel):
    agent_name: str
    success: bool
    output_text: str
    files_modified: list[str] = Field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    duration_seconds: float = 0.0


class PipelineResult(BaseModel):
    task: TaskState
    dev_result: Optional[AgentResult] = None
    review_result: Optional[AgentResult] = None
    qa_result: Optional[AgentResult] = None
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_duration_seconds: float = 0.0
