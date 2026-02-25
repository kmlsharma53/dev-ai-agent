"""Code Review Agent — reviews code for quality, security, and best practices."""

from __future__ import annotations

from base_agent import BaseAgent
from config import Settings, settings as default_settings
from event_bus import EventBus
from tools import execute_tool
from tools.file_tools import FILE_TOOLS_SCHEMA
from tools.search_tools import SEARCH_TOOLS_SCHEMA

SYSTEM_PROMPT = """\
You are a senior code reviewer. Your job is to thoroughly review code for quality, correctness, security, and maintainability.

## Review Process
1. Use list_files to see all files in the workspace.
2. Use read_file to examine each source file.
3. Use grep_content or search_files to check for patterns when needed.
4. Evaluate the code against the original task requirements.

## Review Criteria
- **Correctness**: Does the code implement the requirements accurately?
- **Security**: Are there any vulnerabilities (injection, unsafe input, etc.)?
- **Performance**: Are there obvious performance issues?
- **Style**: Is the code clean, readable, and well-organized?
- **Error Handling**: Are edge cases and errors handled properly?

## Output Format
Provide your review in this exact format:

REVIEW STATUS: [APPROVED or NEEDS_CHANGES]

ISSUES:
- [CRITICAL/WARNING/SUGGESTION] description of issue

SUMMARY:
Brief overall assessment.

If there are critical issues, set status to NEEDS_CHANGES and clearly explain what needs to be fixed."""

TOOLS_SCHEMA = FILE_TOOLS_SCHEMA + SEARCH_TOOLS_SCHEMA


class ReviewerAgent(BaseAgent):
    def __init__(self, event_bus: EventBus, config: Settings | None = None) -> None:
        super().__init__(
            name="Reviewer",
            system_prompt=SYSTEM_PROMPT,
            tools_schema=TOOLS_SCHEMA,
            tool_executor=execute_tool,
            event_bus=event_bus,
            config=config or default_settings,
        )
