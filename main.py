"""
InsightFlow — FastAPI Backend
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import json
import asyncio
from datetime import datetime
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from agents.orchestrator import InsightFlowOrchestrator
from mcp_servers.alert_server import list_alerts, acknowledge_alert, get_alert_history
from mcp_servers.db_server import list_datasets
from config import APP_HOST, APP_PORT

app = FastAPI(title="InsightFlow API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve dashboard UI
app.mount("/dashboard", StaticFiles(directory="dashboard"), name="dashboard")

@app.get("/ui")
async def ui():
    return FileResponse("dashboard/index.html")

_orchestrator: InsightFlowOrchestrator | None = None

def get_orchestrator() -> InsightFlowOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = InsightFlowOrchestrator()
    return _orchestrator

class QueryRequest(BaseModel):
    query: str
    include_report: bool = True

class AcknowledgeRequest(BaseModel):
    alert_id: str

@app.get("/")
async def root():
    return {"service": "InsightFlow API", "version": "1.0.0", "ui": "/ui", "docs": "/docs"}

@app.get("/api/status")
async def status():
    return get_orchestrator().get_status()

@app.get("/api/datasets")
async def datasets():
    return list_datasets()

@app.post("/api/query")
async def query(req: QueryRequest):
    try:
        result = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: get_orchestrator().run(req.query, req.include_report),
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/dashboard")
async def dashboard():
    try:
        result = await asyncio.get_event_loop().run_in_executor(
            None,
            get_orchestrator().run_full_dashboard,
        )
        return {"status": "ok", "data": result, "timestamp": datetime.now().isoformat()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/alerts")
async def get_alerts(severity: str | None = None, unack_only: bool = False, limit: int = 20):
    return list_alerts(severity=severity, unacknowledged_only=unack_only, limit=limit)

@app.post("/api/alerts/acknowledge")
async def ack_alert(req: AcknowledgeRequest):
    return acknowledge_alert(req.alert_id)

@app.get("/api/alerts/history")
async def alert_history(days: int = 7):
    return get_alert_history(days=days)

@app.get("/api/reports")
async def list_reports():
    return get_orchestrator().reporter.skill_list_reports()

@app.get("/api/history")
async def conversation_history():
    return {"history": get_orchestrator().get_conversation_history()}

connected_clients: list[WebSocket] = []

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    connected_clients.append(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            if payload.get("action") == "query":
                result = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: get_orchestrator().run(payload.get("query", ""), True),
                )
                await websocket.send_json({"type": "query_result", "data": result})
            elif payload.get("action") == "ping":
                await websocket.send_json({"type": "pong", "timestamp": datetime.now().isoformat()})
    except WebSocketDisconnect:
        connected_clients.remove(websocket)
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass

if __name__ == "__main__":
    import uvicorn
    print("\n🚀 Starting InsightFlow API server...")
    print(f"   URL: http://{APP_HOST}:{APP_PORT}")
    print(f"   UI:  http://localhost:{APP_PORT}/ui")
    print(f"   Docs: http://localhost:{APP_PORT}/docs\n")
    #uvicorn.run("main:app", host=APP_HOST, port=APP_PORT, reload=True, log_level="info")
    uvicorn.run("main:app", host=APP_HOST, port=APP_PORT, reload=True, log_level="info", timeout_keep_alive=120)