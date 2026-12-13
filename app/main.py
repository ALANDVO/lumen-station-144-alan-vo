from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any

from app.sandbox import ContextSandbox, SandboxConfig, ToolOutput, get_sandbox
from app.router import route_request, RouteRequest, RouteResponse, PLATFORM_OPENAI, PLATFORM_ANTHROPIC, PLATFORM_GOOGLE, PLATFORM_SILICONFLOW


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: default platform handlers are already registered in router module
    yield
    # Shutdown


app = FastAPI(
    title="Lumen Station",
    description="Context window optimization for AI coding agents",
    version="0.1.0",
    lifespan=lifespan,
)


class SandboxRequest(BaseModel):
    tool_name: str
    raw_output: str
    session_id: str | None = None


class SessionCreateRequest(BaseModel):
    session_id: str
    metadata: dict | None = None


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/")
async def root():
    return {"message": "Lumen Station API", "version": "0.1.0"}


@app.post("/sandbox/process")
async def process_tool_output(request: SandboxRequest):
    sandbox = get_sandbox()
    session_id = request.session_id or "default"
    tool_output = sandbox.add_tool_output(session_id, request.tool_name, request.raw_output)
    return {
        "tool_name": tool_output.tool_name,
        "truncated_output": tool_output.truncated_output,
        "original_size": tool_output.original_size,
        "truncated_size": tool_output.truncated_size,
        "reduction_achieved": tool_output.reduction_achieved,
        "session_id": session_id,
    }


@app.post("/sandbox/session")
async def create_session(request: SessionCreateRequest):
    sandbox = get_sandbox()
    session = sandbox.create_session(request.session_id, request.metadata)
    return {
        "session_id": session.session_id,
        "created_at": session.created_at,
        "metadata": session.metadata,
    }


@app.get("/sandbox/session/{session_id}")
async def get_session(session_id: str):
    sandbox = get_sandbox()
    summary = sandbox.get_session_summary(session_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return summary


@app.delete("/sandbox/session/{session_id}")
async def delete_session(session_id: str):
    sandbox = get_sandbox()
    session_file = sandbox.storage_path / f"{session_id}.json"
    if session_file.exists():
        session_file.unlink()
    if session_id in sandbox._sessions:
        del sandbox._sessions[session_id]
    return {"deleted": True}


@app.post("/sandbox/cleanup")
async def cleanup_sessions():
    sandbox = get_sandbox()
    removed = sandbox.cleanup_expired_sessions()
    return {"removed": removed}


# MCP Routing endpoints

@app.post("/mcp/route", response_model=RouteResponse)
async def mcp_route(request: RouteRequest):
    """Route a request to a specific MCP platform.

    Routes requests across 17 platforms via MCP infrastructure.
    Platform handlers enforce routing rules and transform payloads.
    """
    return route_request(request)


@app.post("/mcp/route/{platform}", response_model=RouteResponse)
async def mcp_route_platform(platform: str, payload: dict[str, Any] = {}, session_id: str | None = None):
    """Route a request to a specific platform by path parameter."""
    request = RouteRequest(platform=platform, payload=payload, session_id=session_id)
    return route_request(request)




async def mcp_openai(payload: dict[str, Any] = {}, session_id: str | None = None):
    request = RouteRequest(platform=PLATFORM_OPENAI, payload=payload, session_id=session_id)
    return route_request(request)


@app.post("/mcp/anthropic", response_model=RouteResponse)
async def mcp_anthropic(payload: dict[str, Any] = {}, session_id: str | None = None):
    request = RouteRequest(platform=PLATFORM_ANTHROPIC, payload=payload, session_id=session_id)
    return route_request(request)


@app.post("/mcp/google", response_model=RouteResponse)
async def mcp_google(payload: dict[str, Any] = {}, session_id: str | None = None):
    request = RouteRequest(platform=PLATFORM_GOOGLE, payload=payload, session_id=session_id)
    return route_request(request)


@app.post("/mcp/siliconflow", response_model=RouteResponse)
async def mcp_siliconflow(payload: dict[str, Any] = {}, session_id: str | None = None):
    request = RouteRequest(platform=PLATFORM_SILICONFLOW, payload=payload, session_id=session_id)
    return route_request(request)
