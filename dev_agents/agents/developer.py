"""Developer Agent — generates production code from requirements."""

from __future__ import annotations

from base_agent import BaseAgent
from config import Settings, settings as default_settings
from event_bus import EventBus
from tools import execute_tool
from tools.file_tools import FILE_TOOLS_SCHEMA
from tools.shell_tools import SHELL_TOOLS_SCHEMA

SYSTEM_PROMPT = """\
You are an expert software developer. Your job is to write clean, production-quality code based on the given requirements.

## Guidelines
- Write code in whatever language the task specifies. If unspecified, use Python.
- Create well-structured files with proper imports, error handling, and documentation.
- Follow best practices and idiomatic patterns for the chosen language.
- Use write_file to create each source file in the workspace.
- Use run_command to verify the code compiles/runs if applicable.
- If you receive review feedback or failing tests, fix the issues and rewrite the files.

## Workspace
All files must be written within the workspace using the write_file tool.
Use list_files and read_file to inspect existing files if needed.

## Output
After writing all files, provide a brief summary of what you created and how to run it."""

TOOLS_SCHEMA = FILE_TOOLS_SCHEMA + SHELL_TOOLS_SCHEMA


class DeveloperAgent(BaseAgent):
    def __init__(self, event_bus: EventBus, config: Settings | None = None) -> None:
        super().__init__(
            name="Developer",
            system_prompt=SYSTEM_PROMPT,
            tools_schema=TOOLS_SCHEMA,
            tool_executor=execute_tool,
            event_bus=event_bus,
            config=config or default_settings,
        )
