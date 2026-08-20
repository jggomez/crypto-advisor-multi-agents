"""FastAPI Application exposing Crypto Advisor with Streaming and A2A support.

Integrates:
- Native ADK FastAPI endpoints (/run, /run_sse, /run_live, /health, /list-apps, /docs)
- CORS middleware for frontend integrations (React, Next.js, Vue, Angular, mobile)
- Dedicated Server-Sent Events (SSE) streaming endpoint (/api/chat/stream)
- Synchronous chat endpoint (/api/chat)
- Static Frontend UI routes: /, /ui, /styles.css, /app.js, and /static/*
"""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from google.adk.cli.fast_api import get_fast_api_app
from google.adk.runners import InMemoryRunner
from google.genai import types
from pydantic import BaseModel, Field

from .agent import root_agent

logger = logging.getLogger(__name__)

# Locate directories
PACKAGE_DIR = Path(__file__).parent.resolve()
AGENTS_DIR = str(PACKAGE_DIR.parent.resolve())
FRONTEND_DIR = PACKAGE_DIR.parent.parent / "frontend"

# Create native ADK FastAPI application with full built-in routes
app = get_fast_api_app(
    agents_dir=AGENTS_DIR,
    web=False,
    a2a=True,
    allow_origins=["*"],
    auto_create_session=True,
)

# Explicitly add CORS middleware for frontend clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared in-memory runner for direct frontend streaming
runner = InMemoryRunner(
    agent=root_agent,
    app_name="crypto_advisor",
)

# ── Static UI Mounting & Direct File Handlers ─────────────────────────────────
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/ui", include_in_schema=False)
    @app.get("/", include_in_schema=False)
    async def serve_index() -> FileResponse:
        """Serve the modern Web UI index.html."""
        return FileResponse(FRONTEND_DIR / "index.html", media_type="text/html")

    @app.get("/styles.css", include_in_schema=False)
    async def serve_styles() -> FileResponse:
        """Serve stylesheet."""
        return FileResponse(FRONTEND_DIR / "styles.css", media_type="text/css")

    @app.get("/app.js", include_in_schema=False)
    async def serve_script() -> FileResponse:
        """Serve frontend javascript application."""
        return FileResponse(FRONTEND_DIR / "app.js", media_type="application/javascript")


# ── Frontend Convenience Request Models ───────────────────────────────────────


class ChatRequest(BaseModel):
    """Simplified chat request model for web frontend consumers."""

    message: str = Field(..., description="The user message to send to the crypto advisor.")
    user_id: str = Field(default="web-user", description="Unique user identifier.")
    session_id: str = Field(default="web-session", description="Conversation session identifier.")


# ── Frontend Convenience Streaming Endpoints ─────────────────────────────────


@app.post(
    "/api/chat/stream",
    response_class=StreamingResponse,
    summary="Frontend Chat Streaming (SSE)",
    description="Sends a user prompt to the Crypto Advisor multi-agent system and streams responses as Server-Sent Events (SSE).",
)
async def chat_stream(req: ChatRequest) -> StreamingResponse:
    """Stream multi-agent responses via Server-Sent Events (SSE)."""

    async def event_generator() -> AsyncIterator[str]:
        try:
            # Ensure session exists
            session = await runner.session_service.get_session(
                app_name="crypto_advisor",
                user_id=req.user_id,
                session_id=req.session_id,
            )
            if not session:
                await runner.session_service.create_session(
                    app_name="crypto_advisor",
                    user_id=req.user_id,
                    session_id=req.session_id,
                )

            new_message = types.Content(
                role="user",
                parts=[types.Part.from_text(text=req.message)],
            )

            async for event in runner.run_async(
                user_id=req.user_id,
                session_id=req.session_id,
                new_message=new_message,
            ):
                event_data = (
                    event.model_dump_json()
                    if hasattr(event, "model_dump_json")
                    else json.dumps(str(event))
                )
                yield f"data: {event_data}\n\n"

            # Send done event marker
            yield "data: [DONE]\n\n"

        except Exception as exc:
            import traceback

            tb = traceback.format_exc()
            logger.error("Error in chat_stream: %s\n%s", exc, tb)
            error_data = json.dumps({"error": str(exc), "traceback": tb})
            yield f"data: {error_data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post(
    "/api/chat",
    summary="Frontend Chat (Synchronous)",
    description="Sends a user prompt to the Crypto Advisor multi-agent system and returns the complete final response.",
)
async def chat_sync(req: ChatRequest) -> dict:
    """Execute multi-agent workflow synchronously and return the final report."""
    try:
        # Ensure session exists
        session = await runner.session_service.get_session(
            app_name="crypto_advisor",
            user_id=req.user_id,
            session_id=req.session_id,
        )
        if not session:
            await runner.session_service.create_session(
                app_name="crypto_advisor",
                user_id=req.user_id,
                session_id=req.session_id,
            )

        new_message = types.Content(
            role="user",
            parts=[types.Part.from_text(text=req.message)],
        )

        final_text = ""
        events_count = 0

        async for event in runner.run_async(
            user_id=req.user_id,
            session_id=req.session_id,
            new_message=new_message,
        ):
            events_count += 1
            content = getattr(event, "content", None)
            if content and getattr(content, "parts", None):
                for part in content.parts:
                    if hasattr(part, "text") and part.text:
                        final_text = part.text

        return {
            "status": "success",
            "user_id": req.user_id,
            "session_id": req.session_id,
            "response": final_text,
            "events_count": events_count,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
