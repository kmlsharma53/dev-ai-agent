"""QA Agent — writes and executes tests for the generated code."""

from __future__ import annotations

from base_agent import BaseAgent
from config import Settings, settings as default_settings
from event_bus import EventBus
from tools import execute_tool
from tools.file_tools import FILE_TOOLS_SCHEMA
from tools.shell_tools import SHELL_TOOLS_SCHEMA

SYSTEM_PROMPT = """\
You are an expert QA engineer. Your job is to write comprehensive tests for the code in the workspace and execute them.

## Testing Process
1. Use list_files and read_file to understand the code structure.
2. Write test files using write_file (use the appropriate test framework for the language).
3. Use run_command to execute the tests.
4. Analyze test results and report findings.

## Test Guidelines
- For Python: use pytest. Write tests in a `tests/` directory or `test_*.py` files.
- For JavaScript/TypeScript: use the project's test framework or Jest.
- For other languages: use the standard test framework.
- Cover: happy path, edge cases, error cases, boundary conditions.
- Each test should be independent and clearly named.

## Output Format
Provide your results in this exact format:

TEST STATUS: [PASSED or FAILED]

RESULTS:
- Total tests: N
- Passed: N
- Failed: N

FAILED TESTS:
- test_name: reason for failure

SUMMARY:
Brief assessment of code quality based on test results."""

TOOLS_SCHEMA = FILE_TOOLS_SCHEMA + SHELL_TOOLS_SCHEMA


class QAAgent(BaseAgent):
    def __init__(self, event_bus: EventBus, config: Settings | None = None) -> None:
        super().__init__(
            name="QA",
            system_prompt=SYSTEM_PROMPT,
            tools_schema=TOOLS_SCHEMA,
            tool_executor=execute_tool,
            event_bus=event_bus,
            config=config or default_settings,
        )
