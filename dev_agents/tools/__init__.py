"""Tool definitions and implementations for the multi-agent system."""

from tools.file_tools import FILE_TOOLS_SCHEMA, execute_file_tool
from tools.shell_tools import SHELL_TOOLS_SCHEMA, execute_shell_tool
from tools.search_tools import SEARCH_TOOLS_SCHEMA, execute_search_tool

ALL_TOOLS_SCHEMA = FILE_TOOLS_SCHEMA + SHELL_TOOLS_SCHEMA + SEARCH_TOOLS_SCHEMA

_DISPATCH = {}


def _build_dispatch() -> dict:
    if not _DISPATCH:
        for name in ("read_file", "write_file", "list_files"):
            _DISPATCH[name] = execute_file_tool
        for name in ("run_command",):
            _DISPATCH[name] = execute_shell_tool
        for name in ("search_files", "grep_content"):
            _DISPATCH[name] = execute_search_tool
    return _DISPATCH


def execute_tool(name: str, tool_input: dict, workspace: str) -> str:
    """Route a tool call to the correct executor."""
    dispatch = _build_dispatch()
    executor = dispatch.get(name)
    if executor is None:
        return f"Error: Unknown tool '{name}'"
    try:
        return executor(name, tool_input, workspace)
    except Exception as e:
        return f"Error executing {name}: {e}"
