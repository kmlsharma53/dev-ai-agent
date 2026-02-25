"""Base agent class — agentic loop with event emission and token tracking."""

from __future__ import annotations

import time
from collections.abc import Callable

import anthropic

from config import Settings, settings as default_settings
from event_bus import EventBus
from models import AgentEvent, AgentResult, EventType


class BaseAgent:
    """Reusable agent with an agentic loop, tool use, and monitoring events."""

    def __init__(
        self,
        name: str,
        system_prompt: str,
        tools_schema: list[dict],
        tool_executor: Callable[[str, dict, str], str],
        event_bus: EventBus,
        config: Settings | None = None,
    ) -> None:
        self.name = name
        self.system_prompt = system_prompt
        self.tools_schema = tools_schema
        self.tool_executor = tool_executor
        self.event_bus = event_bus
        self.config = config or default_settings
        self.client = anthropic.Anthropic()

    def _emit(self, event_type: EventType, data: dict | None = None, **token_kwargs: int) -> None:
        self.event_bus.emit(
            AgentEvent(
                agent_name=self.name,
                event_type=event_type,
                data=data or {},
                input_tokens=token_kwargs.get("input_tokens", 0),
                output_tokens=token_kwargs.get("output_tokens", 0),
            )
        )

    def run(self, task: str, context: str = "", workspace: str = "") -> AgentResult:
        """Execute the agentic loop for a given task.

        Args:
            task: The main task description.
            context: Additional context from previous agents (e.g. review feedback).
            workspace: Path to the workspace directory for tool execution.

        Returns:
            AgentResult with output text, token usage, and files modified.
        """
        start_time = time.time()
        total_input_tokens = 0
        total_output_tokens = 0
        files_modified: list[str] = []

        # Build the user message
        user_content = task
        if context:
            user_content = f"{task}\n\n--- Context from previous stage ---\n{context}"

        messages: list[dict] = [{"role": "user", "content": user_content}]

        self._emit(EventType.AGENT_STARTED, {"task": task[:200]})

        try:
            for iteration in range(self.config.max_iterations):
                # Build API call kwargs
                api_kwargs: dict = {
                    "model": self.config.model,
                    "max_tokens": self.config.max_tokens,
                    "system": self.system_prompt,
                    "messages": messages,
                }
                if self.tools_schema:
                    api_kwargs["tools"] = self.tools_schema

                response = self.client.messages.create(**api_kwargs)

                # Track tokens
                total_input_tokens += response.usage.input_tokens
                total_output_tokens += response.usage.output_tokens

                # Append assistant response to conversation
                messages.append({"role": "assistant", "content": response.content})

                # Check if done
                if response.stop_reason == "end_turn":
                    text_parts = [
                        block.text
                        for block in response.content
                        if block.type == "text"
                    ]
                    output_text = "\n".join(text_parts)

                    duration = time.time() - start_time
                    self._emit(
                        EventType.AGENT_COMPLETED,
                        {"output_preview": output_text[:300], "iterations": iteration + 1},
                        input_tokens=total_input_tokens,
                        output_tokens=total_output_tokens,
                    )

                    return AgentResult(
                        agent_name=self.name,
                        success=True,
                        output_text=output_text,
                        files_modified=files_modified,
                        input_tokens=total_input_tokens,
                        output_tokens=total_output_tokens,
                        duration_seconds=round(duration, 2),
                    )

                # Handle tool use
                if response.stop_reason == "tool_use":
                    tool_results = []
                    for block in response.content:
                        if block.type == "tool_use":
                            self._emit(
                                EventType.TOOL_USE,
                                {"tool": block.name, "input": _truncate_input(block.input)},
                            )

                            result = self.tool_executor(block.name, block.input, workspace)

                            # Track file modifications
                            if block.name == "write_file" and "filepath" in block.input:
                                files_modified.append(block.input["filepath"])

                            self._emit(
                                EventType.TOOL_RESULT,
                                {"tool": block.name, "result_preview": result[:200]},
                            )

                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": result,
                            })

                    messages.append({"role": "user", "content": tool_results})

            # Exceeded max iterations
            duration = time.time() - start_time
            self._emit(EventType.AGENT_ERROR, {"error": "Max iterations reached"})
            return AgentResult(
                agent_name=self.name,
                success=False,
                output_text="Reached maximum iterations without completing the task.",
                files_modified=files_modified,
                input_tokens=total_input_tokens,
                output_tokens=total_output_tokens,
                duration_seconds=round(duration, 2),
            )

        except Exception as e:
            duration = time.time() - start_time
            self._emit(EventType.AGENT_ERROR, {"error": str(e)})
            return AgentResult(
                agent_name=self.name,
                success=False,
                output_text=f"Agent error: {e}",
                files_modified=files_modified,
                input_tokens=total_input_tokens,
                output_tokens=total_output_tokens,
                duration_seconds=round(duration, 2),
            )


def _truncate_input(tool_input: dict) -> dict:
    """Truncate large values in tool input for event logging."""
    result = {}
    for k, v in tool_input.items():
        if isinstance(v, str) and len(v) > 200:
            result[k] = v[:200] + "..."
        else:
            result[k] = v
    return result
