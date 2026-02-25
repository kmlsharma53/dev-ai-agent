"""Pub/sub event bus for inter-agent communication and dashboard updates."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any

from models import AgentEvent


class EventBus:
    """Simple pub/sub event bus with history for replay."""

    def __init__(self) -> None:
        self._subscribers: list[Callable[[AgentEvent], Any]] = []
        self._async_queues: list[asyncio.Queue[AgentEvent]] = []
        self._history: list[AgentEvent] = []

    def subscribe(self, callback: Callable[[AgentEvent], Any]) -> None:
        """Register a synchronous callback for events."""
        self._subscribers.append(callback)

    def subscribe_async(self) -> asyncio.Queue[AgentEvent]:
        """Create an async queue that receives all events (for WebSocket)."""
        queue: asyncio.Queue[AgentEvent] = asyncio.Queue()
        self._async_queues.append(queue)
        return queue

    def unsubscribe_async(self, queue: asyncio.Queue[AgentEvent]) -> None:
        """Remove an async subscriber queue."""
        self._async_queues = [q for q in self._async_queues if q is not queue]

    def emit(self, event: AgentEvent) -> None:
        """Publish an event to all subscribers."""
        self._history.append(event)

        for callback in self._subscribers:
            try:
                callback(event)
            except Exception:
                pass  # Don't let subscriber errors break the pipeline

        for queue in self._async_queues:
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                pass

    def get_history(self) -> list[AgentEvent]:
        """Return all recorded events."""
        return list(self._history)

    def clear_history(self) -> None:
        self._history.clear()

    def to_json_history(self) -> list[dict]:
        """Serialize event history for the REST API."""
        return [json.loads(e.model_dump_json()) for e in self._history]
