"""
FastAPI application for LangManus.
"""

import json
import logging
from typing import Dict, List, Any, Optional, Union
from fastapi.responses import Response
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse
import asyncio
from typing import AsyncGenerator, Dict, List, Any
from contextlib import asynccontextmanager

from src.graph import build_graph
from src.config import TEAM_MEMBERS
from src.service.workflow_service import run_agent_workflow
from src.tools import ingest_database_metadata_tool
from src.service.feedback_service import ingest_like_event
from src.api.auth import router as auth_router
from src.database import engine, Base
from src.models.user import User  # Ensure User is imported so it's registered with Base

# Configure logging
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="LangManus API",
    description="API for LangManus LangGraph-based agent workflow",
    version="0.1.0",
)
Base.metadata.create_all(bind=engine)

app.include_router(auth_router)


# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Serve static files from the assets directory
ASSETS_DIR = "assets"
if not os.path.exists(ASSETS_DIR):
    os.makedirs(ASSETS_DIR)
app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")

# Create the graph
graph = build_graph()


class ContentItem(BaseModel):
    type: str = Field(..., description="The type of content (text, image, etc.)")
    text: Optional[str] = Field(None, description="The text content if type is 'text'")
    image_url: Optional[str] = Field(
        None, description="The image URL if type is 'image'"
    )


class ChatMessage(BaseModel):
    role: str = Field(
        ..., description="The role of the message sender (user or assistant)"
    )
    content: Union[str, List[ContentItem]] = Field(
        ...,
        description="The content of the message, either a string or a list of content items",
    )


class ChatRequest(BaseModel):
    messages: List[ChatMessage] = Field(..., description="The conversation history")
    debug: Optional[bool] = Field(False, description="Whether to enable debug logging")
    deep_thinking_mode: Optional[bool] = Field(
        False, description="Whether to enable deep thinking mode"
    )
    search_before_planning: Optional[bool] = Field(
        False, description="Whether to search before planning"
    )


class LikeRequest(BaseModel):
    message_id: str = Field(..., description="The ID of the message being liked")
    question: str = Field(..., description="The user question associated with the answer")
    answer: str = Field(..., description="The assistant answer being liked")


@app.post("/api/feedback/like")
async def like_message(request: LikeRequest):
    """
    Endpoint to process a 'like' on a message, ingesting it into the graph database.
    """
    try:
        logger.info(f"Received like for message {request.message_id}")
        result = await ingest_like_event(request.message_id, request.question, request.answer)
        if result.get("status") == "error":
            raise HTTPException(status_code=500, detail=result.get("message"))
        return result
    except Exception as e:
        logger.error(f"Error processing like: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/ingest/metadata")
async def ingest_metadata():
    """
    Endpoint to trigger ingestion of database metadata into the knowledge graph.
    """
    try:
        logger.info("Starting metadata ingestion via API")
        result = await ingest_database_metadata_tool.ainvoke({})
        return {"status": "success", "message": result}
    except Exception as e:
        logger.error(f"Metadata ingestion failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/image")
def get_workflow_image():
    graph = build_graph()
    graph = graph.get_graph()
    from langchain_core.runnables.graph import CurveStyle
    mermaid_syntax = graph.draw_mermaid(
                curve_style=CurveStyle.LINEAR,
                node_colors=None,
                wrap_label_n_words=9,
            )
    from langchain_core.runnables.graph_mermaid import _render_mermaid_using_api
    img = _render_mermaid_using_api(
                mermaid_syntax=mermaid_syntax,
                output_file_path=None,
                background_color="white",
            )
    return Response(content=img, media_type="image/jpeg")



@app.post("/api/chat/stream")
async def chat_endpoint(request: ChatRequest, req: Request):
    """
    Chat endpoint for LangGraph invoke.

    Args:
        request: The chat request
        req: The FastAPI request object for connection state checking

    Returns:
        The streamed response
    """
    try:
        # Convert Pydantic models to dictionaries and normalize content format
        messages = []
        for msg in request.messages:
            message_dict = {"role": msg.role}

            # Handle both string content and list of content items
            if isinstance(msg.content, str):
                message_dict["content"] = msg.content
            else:
                # For content as a list, convert to the format expected by the workflow
                content_items = []
                for item in msg.content:
                    if item.type == "text" and item.text:
                        content_items.append({"type": "text", "text": item.text})
                    elif item.type == "image" and item.image_url:
                        content_items.append(
                            {"type": "image", "image_url": item.image_url}
                        )

                message_dict["content"] = content_items

            messages.append(message_dict)

        async def event_generator():
            try:
                async for event in run_agent_workflow(
                    messages,
                    request.debug,
                    request.deep_thinking_mode,
                    request.search_before_planning,
                ):
                    # Check if client is still connected
                    if await req.is_disconnected():
                        logger.info("Client disconnected, stopping workflow")
                        break
                    yield {
                        "event": event["event"],
                        "data": json.dumps(event["data"], ensure_ascii=False),
                    }
            except asyncio.CancelledError:
                logger.info("Stream processing cancelled")
                raise

        return EventSourceResponse(
            event_generator(),
            media_type="text/event-stream",
            sep="\n",
        )
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


