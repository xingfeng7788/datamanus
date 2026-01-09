"""
FastAPI application for LangManus.
"""

import json
import logging
import base64
import uuid
import time
import re
from typing import Dict, List, Any, Optional, Union
from fastapi.responses import Response
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from pydantic import BaseModel, Field
from sqlalchemy import func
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
from src.api.history import router as history_router
from src.database import engine, Base, get_db
from src.models.user import User
from src.models.chat import Conversation, Message, MessageRole
from src.api.dependencies import get_current_user
from fastapi import Depends
from sqlalchemy.orm import Session
import jwt
from src.service.auth import SECRET_KEY, ALGORITHM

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
app.include_router(history_router)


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

UPLOAD_DIR = os.path.join(ASSETS_DIR, "uploads")
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

def save_base64_image(base64_str: str) -> str:
    """
    Decodes a base64 string and saves it as an image file.
    Returns the relative path to the saved file (e.g., 'assets/uploads/image.png').
    """
    try:
        # Check if it has the data prefix
        if "," in base64_str:
            header, encoded = base64_str.split(",", 1)
        else:
            encoded = base64_str

        # Generate a unique filename
        filename = f"{int(time.time())}_{uuid.uuid4().hex}.png"
        filepath = os.path.join(UPLOAD_DIR, filename)

        with open(filepath, "wb") as f:
            f.write(base64.b64decode(encoded))
            
        return filepath
    except Exception as e:
        logger.error(f"Failed to save base64 image: {e}")
        return None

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
    conversation_id: Optional[int] = Field(None, description="The ID of the conversation")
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
async def chat_endpoint(request: ChatRequest, req: Request, user: User = Depends(get_current_user)):
    """
    Chat endpoint for LangGraph invoke.

    Args:
        request: The chat request
        req: The FastAPI request object for connection state checking
        user: The authenticated user

    Returns:
        The streamed response
    """
    try:
        # Get DB session
        # We manually manage this session to ensure it stays open during the async stream
        # and is properly closed in the finally block.
        db = next(get_db())
        
        # We already have the authenticated 'user' from the dependency.
        # However, that 'user' object is attached to the session from the dependency.
        # Since we are opening a new 'db' session here for the long-running stream,
        # we can just use user.id.

        # Handle Conversation
        conversation_id = request.conversation_id
        if conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id, 
                Conversation.user_id == user.id
            ).first()
            if not conversation:
                 # If provided ID not found, create new.
                 conversation = Conversation(user_id=user.id)
                 db.add(conversation)
                 db.commit()
                 db.refresh(conversation)
                 conversation_id = conversation.id
            else:
                 conversation.updated_at = func.now()
                 db.commit()
        else:
            conversation = Conversation(user_id=user.id)
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            conversation_id = conversation.id

        # Save User Message (the last one)
        if request.messages:
            last_msg = request.messages[-1]
            if last_msg.role == "user":
                # Check if it's string or list
                content_to_save = last_msg.content
                if isinstance(content_to_save, list):
                    content_to_save = json.dumps([item.dict() for item in content_to_save])
                
                user_message = Message(
                    conversation_id=conversation_id,
                    role=MessageRole.USER,
                    content=content_to_save
                )
                db.add(user_message)
                
                # Update title if it's the first message
                if not conversation.title:
                    if isinstance(last_msg.content, list):
                        # Extract text from list
                        text_parts = [item.text for item in last_msg.content if item.type == "text" and item.text]
                        title_text = " ".join(text_parts) if text_parts else "New Chat"
                        conversation.title = title_text[:50] + "..."
                    else:
                        conversation.title = content_to_save[:50] + "..." if isinstance(content_to_save, str) else "New Chat"
                
                db.commit()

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
                        # Check if image_url is base64
                        if item.image_url.startswith("data:image"):
                            saved_path = save_base64_image(item.image_url)
                            if saved_path:
                                # Inject path into text so tools can use it
                                if content_items and content_items[0]["type"] == "text":
                                    content_items[0]["text"] += f"\n\n[System: Image uploaded and saved to {saved_path}]"
                                else:
                                    content_items.insert(0, {"type": "text", "text": f"[System: Image uploaded and saved to {saved_path}]"})
                                
                                # Use standard OpenAI format for image_url
                                content_items.append(
                                    {"type": "image_url", "image_url": {"url": item.image_url}}
                                )
                        else:
                            content_items.append(
                                {"type": "image_url", "image_url": {"url": item.image_url}}
                            )

                message_dict["content"] = content_items

            messages.append(message_dict)

        async def event_generator():
            execution_events = []
            report_content = ""
            current_agent = None
            
            try:
                # Yield conversation_id first so frontend knows it
                yield {
                    "event": "metadata",
                    "data": json.dumps({"conversation_id": conversation_id})
                }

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
                    
                    # Store event for execution log
                    execution_events.append(event)

                    # Track current agent to identify report content
                    if event["event"] == "start_of_agent":
                        current_agent = event["data"].get("agent_name")
                    
                    # Accumulate report content
                    # We assume 'reporter' gives the final answer. 
                    # Also 'coordinator' might give handoff message which is final answer.
                    if event["event"] == "message":
                         data = event["data"]
                         if isinstance(data, dict):
                             delta = data.get("delta", {})
                             content = delta.get("content", "")
                             if content:
                                 # Heuristic: If reporter is speaking, it's the report.
                                 if current_agent == "reporter":
                                     report_content += content
                                 # Also if coordinator is speaking, it might be the answer if it's not a tool call wrapper?
                                 # In run_agent_workflow, coordinator sends 'handoff' messages or direct answers.
                                 # Let's assume coordinator messages are also part of the "answer" if reporter didn't speak?
                                 # Or maybe just capture everything from reporter.
                                 elif current_agent == "coordinator":
                                     # Coordinator might be chatting directly
                                     report_content += content

                    yield {
                        "event": event["event"],
                        "data": json.dumps(event["data"], ensure_ascii=False),
                    }
            except asyncio.CancelledError:
                logger.info("Stream processing cancelled")
                raise
            except Exception as e:
                logger.error(f"Error in stream processing: {e}")
                raise
            finally:
                 if execution_events:
                     try:
                         # Check if conversation still exists (it should)
                         # Add message
                         assistant_message = Message(
                            conversation_id=conversation_id,
                            role=MessageRole.ASSISTANT,
                            content=json.dumps(execution_events, ensure_ascii=False),
                            report=report_content if report_content else None
                         )
                         db.add(assistant_message)
                         db.commit()
                     except Exception as e:
                         logger.error(f"Failed to save assistant message: {e}")
                         db.rollback()
                 
                 db.close()

        return EventSourceResponse(
            event_generator(),
            media_type="text/event-stream",
            sep="\n",
        )
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


