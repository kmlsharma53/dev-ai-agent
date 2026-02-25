"""Search tools — find files by pattern and search file content."""

import re
from pathlib import Path

SEARCH_TOOLS_SCHEMA = [
    {
        "name": "search_files",
        "description": "Search for files matching a glob pattern in the workspace (e.g. '**/*.py').",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {
                    "type": "string",
                    "description": "Glob pattern to match files (e.g. '**/*.py', 'src/*.js')",
                },
                "directory": {
                    "type": "string",
                    "description": "Relative directory to search in (use '.' for workspace root)",
                },
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "grep_content",
        "description": "Search for a regex pattern in a file. Returns matching lines with line numbers.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {
                    "type": "string",
                    "description": "Regex pattern to search for",
                },
                "filepath": {
                    "type": "string",
                    "description": "Relative path to the file to search in",
                },
            },
            "required": ["pattern", "filepath"],
        },
    },
]


def _safe_path(workspace: str, filepath: str) -> Path:
    base = Path(workspace).resolve()
    target = (base / filepath).resolve()
    if not str(target).startswith(str(base)):
        raise ValueError(f"Path '{filepath}' escapes workspace boundary")
    return target


def execute_search_tool(name: str, tool_input: dict, workspace: str) -> str:
    if name == "search_files":
        directory = tool_input.get("directory", ".")
        dir_path = _safe_path(workspace, directory)
        if not dir_path.is_dir():
            return f"Error: Directory '{directory}' not found."
        base = Path(workspace).resolve()
        matches = sorted(
            str(p.relative_to(base))
            for p in dir_path.glob(tool_input["pattern"])
            if p.is_file()
        )
        if not matches:
            return "No files matched the pattern."
        return "\n".join(matches)

    if name == "grep_content":
        path = _safe_path(workspace, tool_input["filepath"])
        if not path.exists():
            return f"Error: File '{tool_input['filepath']}' not found."
        try:
            regex = re.compile(tool_input["pattern"])
        except re.error as e:
            return f"Error: Invalid regex pattern: {e}"
        lines = path.read_text(encoding="utf-8").splitlines()
        matches = []
        for i, line in enumerate(lines, 1):
            if regex.search(line):
                matches.append(f"{i}: {line}")
        if not matches:
            return "No matches found."
        return "\n".join(matches)

    return f"Error: Unknown search tool '{name}'"
