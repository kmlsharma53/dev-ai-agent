"""Shell execution tool — run commands in the workspace directory."""

import subprocess
from pathlib import Path

SHELL_TOOLS_SCHEMA = [
    {
        "name": "run_command",
        "description": (
            "Execute a shell command in the workspace directory. "
            "Use for running tests, installing dependencies, or checking output. "
            "Returns stdout and stderr. Commands are subject to a 30-second timeout."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "Shell command to execute (e.g. 'python -m pytest tests/')",
                }
            },
            "required": ["command"],
        },
    },
]


def execute_shell_tool(name: str, tool_input: dict, workspace: str, timeout: int = 30) -> str:
    if name != "run_command":
        return f"Error: Unknown shell tool '{name}'"

    command = tool_input["command"]
    cwd = Path(workspace).resolve()

    if not cwd.is_dir():
        return f"Error: Workspace directory '{workspace}' does not exist."

    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output_parts = []
        if result.stdout:
            output_parts.append(f"STDOUT:\n{result.stdout}")
        if result.stderr:
            output_parts.append(f"STDERR:\n{result.stderr}")
        output_parts.append(f"Exit code: {result.returncode}")
        return "\n".join(output_parts)

    except subprocess.TimeoutExpired:
        return f"Error: Command timed out after {timeout}s: {command}"
    except Exception as e:
        return f"Error running command: {e}"
