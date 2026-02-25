"""Configuration for the multi-agent system."""

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Settings:
    model: str = "claude-opus-4-6"
    max_tokens: int = 16000
    max_iterations: int = 15
    max_retries: int = 2
    workspace_root: Path = field(default_factory=lambda: Path.cwd() / "workspaces")
    dashboard_host: str = "127.0.0.1"
    dashboard_port: int = 8080
    command_timeout: int = 30


settings = Settings()
