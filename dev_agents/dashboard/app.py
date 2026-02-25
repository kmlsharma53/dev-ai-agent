"""FastAPI dashboard — serves the monitoring UI and WebSocket for real-time events."""

from __future__ import annotations

import asyncio
import json
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse

from config import settings
from event_bus import EventBus
from models import AgentEvent

# Shared state — set by run.py before starting the server
event_bus: EventBus | None = None
pipeline_status: dict = {"status": "idle", "task": None}

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title="Dev Agents Dashboard", lifespan=lifespan)


# --- REST endpoints ---

@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/events")
async def get_events():
    if event_bus is None:
        return JSONResponse([])
    return JSONResponse(event_bus.to_json_history())


@app.get("/api/status")
async def get_status():
    return JSONResponse(pipeline_status)


@app.post("/api/task")
async def submit_task(request: Request):
    """Submit a task to the pipeline (runs in background thread)."""
    body = await request.json()
    task = body.get("task", "")
    if not task:
        return JSONResponse({"error": "No task provided"}, status_code=400)

    from orchestrator import Orchestrator

    def run_in_thread():
        global pipeline_status
        pipeline_status = {"status": "running", "task": task}
        orchestrator = Orchestrator(event_bus)
        result = orchestrator.run_pipeline(task)
        pipeline_status = {
            "status": result.task.status.value,
            "task": task,
            "total_input_tokens": result.total_input_tokens,
            "total_output_tokens": result.total_output_tokens,
            "duration": result.total_duration_seconds,
        }

    thread = threading.Thread(target=run_in_thread, daemon=True)
    thread.start()
    return JSONResponse({"status": "started", "task": task})


# --- WebSocket for real-time updates ---

class ConnectionManager:
    def __init__(self) -> None:
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self.active = [w for w in self.active if w is not ws]

    async def broadcast(self, data: str) -> None:
        for ws in list(self.active):
            try:
                await ws.send_text(data)
            except Exception:
                self.disconnect(ws)


manager = ConnectionManager()


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)

    if event_bus is None:
        await ws.close()
        return

    queue = event_bus.subscribe_async()
    try:
        while True:
            event: AgentEvent = await queue.get()
            data = json.loads(event.model_dump_json())
            await ws.send_json(data)
    except (WebSocketDisconnect, Exception):
        pass
    finally:
        event_bus.unsubscribe_async(queue)
        manager.disconnect(ws)


def start_dashboard(bus: EventBus, host: str | None = None, port: int | None = None) -> threading.Thread:
    """Start the dashboard server in a background thread."""
    import uvicorn

    global event_bus
    event_bus = bus

    _host = host or settings.dashboard_host
    _port = port or settings.dashboard_port

    def run_server():
        uvicorn.run(app, host=_host, port=_port, log_level="warning")

    thread = threading.Thread(target=run_server, daemon=True)
    thread.start()
    return thread
