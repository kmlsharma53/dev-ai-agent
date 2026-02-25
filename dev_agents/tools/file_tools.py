"""File system tools for agents — read, write, list files in the workspace."""

from pathlib import Path

FILE_TOOLS_SCHEMA = [
    {
        "name": "read_file",
        "description": "Read the contents of a file in the workspace. Returns the full file text.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath": {
                    "type": "string",
                    "description": "Relative path to the file within the workspace (e.g. 'src/main.py')",
                }
            },
            "required": ["filepath"],
        },
    },
    {
        "name": "write_file",
        "description": "Create or overwrite a file in the workspace with the given content.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath": {
                    "type": "string",
                    "description": "Relative path for the file within the workspace (e.g. 'src/main.py')",
                },
                "content": {
                    "type": "string",
                    "description": "Full content to write to the file",
                },
            },
            "required": ["filepath", "content"],
        },
    },
    {
        "name": "list_files",
        "description": "List all files in a directory within the workspace. Returns file paths relative to the workspace root.",
        "input_schema": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": "Relative path to directory (use '.' for workspace root)",
                }
            },
            "required": ["directory"],
        },
    },
]


def _safe_path(workspace: str, filepath: str) -> Path:
    """Resolve path and ensure it stays within workspace."""
    base = Path(workspace).resolve()
    target = (base / filepath).resolve()
    if not str(target).startswith(str(base)):
        raise ValueError(f"Path '{filepath}' escapes workspace boundary")
    return target


def execute_file_tool(name: str, tool_input: dict, workspace: str) -> str:
    if name == "read_file":
        path = _safe_path(workspace, tool_input["filepath"])
        if not path.exists():
            return f"Error: File '{tool_input['filepath']}' not found."
        return path.read_text(encoding="utf-8")

    if name == "write_file":
        path = _safe_path(workspace, tool_input["filepath"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(tool_input["content"], encoding="utf-8")
        return f"File written: {tool_input['filepath']} ({len(tool_input['content'])} chars)"

    if name == "list_files":
        dir_path = _safe_path(workspace, tool_input["directory"])
        if not dir_path.is_dir():
            return f"Error: Directory '{tool_input['directory']}' not found."
        base = Path(workspace).resolve()
        files = sorted(
            str(p.relative_to(base))
            for p in dir_path.rglob("*")
            if p.is_file()
        )
        if not files:
            return "No files found."
        return "\n".join(files)

    return f"Error: Unknown file tool '{name}'"
