"""
FastAPI application for DataManus.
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
from src.api.digital_human import router as digital_human_router
from src.api.asr import router as asr_router
from src.service.memory_service import process_user_memory, retrieve_user_memories
from src.api.auth import router as auth_router
from src.api.history import router as history_router
from src.api.admin import router as admin_router
from src.api.system import router as system_router
from src.api.model_config import router as model_config_router
from src.database import engine, Base, get_db
from src.models.user import User
from src.models.chat import Conversation, Message, MessageRole
from src.api.dependencies import get_current_user
from fastapi import Depends
from sqlalchemy.orm import Session
import jwt
from src.service.auth import SECRET_KEY, ALGORITHM, create_access_token
from starlette.middleware.base import BaseHTTPMiddleware

from src.utils.datetime_utils import get_cst_now
from fastapi import BackgroundTasks
from src.models.admin import KnowledgeGraph, DatabaseConfig
from src.models.model_config import ModelProvider, ModelConfig  # 导入模型配置表
from src.database import SessionLocal
from src.tools import ingest_files_tool
# from digitalHuman.engine import EnginePool
# from digitalHuman.agent import AgentPool
# from digitalHuman.utils import config as dh_config

# Configure logging
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="DataManus API",
    description="API for DataManus LangGraph-based agent workflow",
    version="0.1.0",
)

# Add CORS middleware FIRST
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
    expose_headers=["x-token"], # Allow frontend to access the new token header
)

Base.metadata.create_all(bind=engine)

# Initialize Digital Human Engines and Agents


class TokenRefreshMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            try:
                payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
                username = payload.get("sub")
                if username:
                    # Issue new token if valid
                    new_token = create_access_token(data={"sub": username})
                    response.headers["x-token"] = new_token
            except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
                pass
            except Exception as e:
                logger.error(f"Token refresh middleware error: {e}")
                
        return response

app.add_middleware(TokenRefreshMiddleware)

app.include_router(auth_router)
app.include_router(history_router)
app.include_router(admin_router)
app.include_router(system_router)
app.include_router(model_config_router)
app.include_router(digital_human_router, prefix="/api")
app.include_router(asr_router, prefix="/api")


# Serve static files from the assets directory
ASSETS_DIR = "assets"
if not os.path.exists(ASSETS_DIR):
    os.makedirs(ASSETS_DIR)
app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")

UPLOAD_DIR = os.path.join(ASSETS_DIR, "uploads")
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

def save_base64_file(base64_str: str, file_name: Optional[str] = None) -> str:
    """
    Decodes a base64 string and saves it as a file.
    Returns the relative path to the saved file.
    """
    try:
        # Check if it has the data prefix
        if "," in base64_str:
            header, encoded = base64_str.split(",", 1)
            # Try to guess extension from header
            ext = "bin"
            if "image/png" in header: ext = "png"
            elif "image/jpeg" in header: ext = "jpg"
            elif "image/gif" in header: ext = "gif"
            elif "image/webp" in header: ext = "webp"
            elif "text/csv" in header: ext = "csv"
            elif "application/vnd.ms-excel" in header: ext = "xls"
            elif "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in header: ext = "xlsx"
        else:
            encoded = base64_str
            ext = "bin"

        # Use provided filename extension if available and we defaulted to bin
        if file_name and ext == "bin":
             parts = file_name.split(".")
             if len(parts) > 1:
                 ext = parts[-1]

        # Generate a unique filename
        filename = f"{int(time.time())}_{uuid.uuid4().hex}.{ext}"
        filepath = os.path.join(UPLOAD_DIR, filename)

        with open(filepath, "wb") as f:
            f.write(base64.b64decode(encoded))
            
        return filepath
    except Exception as e:
        logger.error(f"Failed to save base64 file: {e}")
        return None

# Create the graph
graph = build_graph()


class ContentItem(BaseModel):
    type: str = Field(..., description="The type of content (text, image, file, etc.)")
    text: Optional[str] = Field(None, description="The text content if type is 'text'")
    image_url: Optional[Union[str, Dict[str, Any]]] = Field(
        None, description="The image URL if type is 'image'"
    )
    url: Optional[Union[str, Dict[str, Any]]] = Field(
        None, description="The generic URL if type is 'image' or 'file'"
    )
    file_name: Optional[str] = Field(None, description="The original file name")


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


class IngestRequest(BaseModel):
    name: str
    database_id: Optional[int] = None
    table_names: Optional[List[str]] = None
    files: Optional[List[str]] = None

async def process_ingestion(kg_id: int, db_id: Optional[int], files: Optional[List[str]]):
    """
    Background task to process knowledge graph ingestion (DB and/or Files).
    """
    # Helper for start
    def _start_ingestion():
        db = SessionLocal()
        try:
            kg = db.query(KnowledgeGraph).filter(KnowledgeGraph.id == kg_id).first()
            if not kg:
                return None
            kg.status = "processing"
            db.commit()
            return {
                "id": kg.id,
                "table_names": kg.table_names
            }
        except Exception as e:
            logger.error(f"Error starting ingestion: {e}")
            return None
        finally:
            db.close()

    # Helper for DB Config
    def _get_db_config():
        db = SessionLocal()
        try:
            c = db.query(DatabaseConfig).filter(DatabaseConfig.id == db_id).first()
            if c:
                return {
                    "name": c.name, "db_type": c.db_type, "host": c.host,
                    "port": c.port, "username": c.username, "password": c.password,
                    "database": c.database, "schema": c.schema
                }
            return None
        finally:
            db.close()

    # Helper for Finish
    def _finish_ingestion(status, msg):
        db = SessionLocal()
        try:
            kg = db.query(KnowledgeGraph).filter(KnowledgeGraph.id == kg_id).first()
            if kg:
                kg.status = status
                kg.error_message = msg if status == "failed" else None
                if status == "completed":
                    kg.completed_at = get_cst_now()
                db.commit()
        except Exception as e:
            logger.error(f"Error finishing ingestion: {e}")
        finally:
            db.close()

    try:
        kg_data = await asyncio.to_thread(_start_ingestion)
        if not kg_data:
            logger.error(f"Ingestion task failed: KG {kg_id} not found or db error")
            return

        target_group_id = str(kg_id)
        messages = []
        has_error = False

        # 1. Process Files
        if files:
            logger.info(f"Invoking file ingestion for KG {kg_id} with {len(files)} files")
            try:
                result = await ingest_files_tool.ainvoke({
                    "file_paths": files,
                    "group_id": target_group_id
                })
                messages.append(f"Files: {str(result)}")
            except Exception as e:
                logger.error(f"File ingestion failed: {e}")
                messages.append(f"File Error: {str(e)}")
                has_error = True

        # 2. Process Database
        if db_id:
            db_config = await asyncio.to_thread(_get_db_config)
            
            if db_config:
                # Parse table names
                target_tables = None
                if kg_data["table_names"]:
                    try:
                        target_tables = json.loads(kg_data["table_names"])
                    except Exception as e:
                        logger.warning(f"Failed to parse table_names for KG {kg_id}: {e}")

                logger.info(f"Invoking DB ingestion for KG {kg_id} using DB {db_config['name']}")
                try:
                    result = await ingest_database_metadata_tool.ainvoke({
                        "db_type": db_config["db_type"],
                        "host": db_config["host"],
                        "port": db_config["port"],
                        "username": db_config["username"],
                        "password": db_config["password"],
                        "database": db_config["database"],
                        "schema": db_config.get("schema"),
                        "table_names": target_tables,
                        "group_id": target_group_id
                    })
                    messages.append(f"DB: {str(result)}")
                    if str(result).startswith("Error"):
                        has_error = True
                except Exception as e:
                    logger.error(f"DB ingestion failed: {e}")
                    messages.append(f"DB Error: {str(e)}")
                    has_error = True
            else:
                messages.append(f"DB Error: Config {db_id} not found")
                has_error = True

        # Final Status Update
        final_status = "failed" if has_error else "completed"
        final_message = "; ".join(messages)
        await asyncio.to_thread(_finish_ingestion, final_status, final_message)
        
    except Exception as e:
        logger.error(f"Ingestion task failed with exception: {e}")
        await asyncio.to_thread(_finish_ingestion, "failed", str(e))

@app.post("/api/ingest/metadata")
async def ingest_metadata(
    request: IngestRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """
    Endpoint to create a Knowledge Graph and trigger ingestion (Files and/or Database).
    """
    try:
        # Validate DB config if provided
        if request.database_id:
            db_config = db.query(DatabaseConfig).filter(DatabaseConfig.id == request.database_id).first()
            if not db_config:
                raise HTTPException(status_code=404, detail="Database configuration not found")

        # Create Knowledge Graph record
        new_kg = KnowledgeGraph(
            name=request.name,
            database_id=request.database_id, # Can be None now
            table_names=json.dumps(request.table_names) if request.table_names else None,
            file_paths=json.dumps(request.files) if request.files else None,
            status="pending",
            user_id=user.id
        )
        db.add(new_kg)
        db.commit()
        db.refresh(new_kg)
        
        logger.info(f"Starting ingestion for KG {new_kg.id}")
        
        background_tasks.add_task(process_ingestion, new_kg.id, request.database_id, request.files)
        
        return {"status": "success", "message": "Knowledge Graph created and ingestion started", "id": new_kg.id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ingestion request failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class IngestAppendRequest(BaseModel):
    kg_id: int
    database_id: Optional[int] = None
    table_names: Optional[List[str]] = None
    files: Optional[List[str]] = None


@app.post("/api/ingest/append")
async def ingest_append(
    request: IngestAppendRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """
    Endpoint to append data (Files and/or Database) to an existing Knowledge Graph.
    """
    try:
        kg = db.query(KnowledgeGraph).filter(KnowledgeGraph.id == request.kg_id).first()
        if not kg:
            raise HTTPException(status_code=404, detail="Knowledge Graph not found")

        # Update KG metadata if DB provided
        if request.database_id:
             # Verify DB exists
             db_config = db.query(DatabaseConfig).filter(DatabaseConfig.id == request.database_id).first()
             if not db_config:
                 raise HTTPException(status_code=404, detail="Database configuration not found")
             
             kg.database_id = request.database_id
             kg.table_names = json.dumps(request.table_names) if request.table_names else None
        
        # Update KG metadata if Files provided
        if request.files:
            current_files = []
            if kg.file_paths:
                try:
                    current_files = json.loads(kg.file_paths)
                except Exception:
                    current_files = []
            
            # Append new files (avoid duplicates if necessary, though same name might be different content)
            # Simple append for now
            current_files.extend(request.files)
            kg.file_paths = json.dumps(current_files)
             
        db.commit()

        logger.info(f"Starting append ingestion for KG {request.kg_id}")
        
        background_tasks.add_task(process_ingestion, request.kg_id, request.database_id, request.files)
        
        return {"status": "success", "message": "Ingestion started"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Append ingestion request failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/image")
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


@app.get("/api/files/content/{path:path}")
def get_file_content(path: str, user: User = Depends(get_current_user)):
    """
    Get file content for preview, available to all authenticated users.
    """
    abs_assets_dir = os.path.abspath(ASSETS_DIR)
    
    # Strip 'assets/' or 'assets\' prefix if present
    if path.startswith(f"{ASSETS_DIR}/") or path.startswith(f"{ASSETS_DIR}\\"):
        path = path[len(ASSETS_DIR)+1:]
        
    safe_path = os.path.normpath(os.path.join(abs_assets_dir, path))
    
    if not safe_path.startswith(abs_assets_dir):
        raise HTTPException(status_code=403, detail="Invalid path")
    
    if not os.path.exists(safe_path) or not os.path.isfile(safe_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    ext = os.path.splitext(safe_path)[1].lower()
    
    try:
        if ext in ['.txt', '.md', '.markdown', '.json', '.yaml', '.yml']:
            with open(safe_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            return {"type": "text", "content": content}
        
        elif ext == '.pdf':
            from pypdf import PdfReader
            reader = PdfReader(safe_path)
            content = ""
            # Limit to first 10 pages for preview to avoid excessive memory usage
            max_pages = min(len(reader.pages), 10)
            for i in range(max_pages):
                content += reader.pages[i].extract_text() + "\n"
            
            if len(reader.pages) > 10:
                content += "\n... (File truncated for preview)"
                
            return {"type": "text", "content": content}
            
        elif ext in ['.xlsx', '.xls', '.csv']:
            import pandas as pd
            import numpy as np
            
            # Read first 100 rows for preview
            if ext == '.csv':
                df = pd.read_csv(safe_path, nrows=100)
            else:
                df = pd.read_excel(safe_path, nrows=100)
            
            # Replace NaN with None (becomes null in JSON)
            df = df.replace({np.nan: None})
            
            # Convert timestamp columns to string
            for col in df.columns:
                if pd.api.types.is_datetime64_any_dtype(df[col]):
                    df[col] = df[col].astype(str)
            
            data = df.to_dict(orient='split')
            return {
                "type": "table", 
                "content": {
                    "columns": data['columns'],
                    "data": data['data']
                }
            }
            
        else:
            return {"type": "other", "content": f"Preview not available for this file type ({ext})"}
    except Exception as e:
        logger.error(f"Error reading file {safe_path}: {e}")
        raise HTTPException(status_code=500, detail=f"Error reading file: {str(e)}")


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
                 conversation.updated_at = get_cst_now()
                 db.commit()
        else:
            conversation = Conversation(user_id=user.id)
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            conversation_id = conversation.id

        # Prepare messages for DB saving and Workflow execution
        db_messages = []
        workflow_messages = []
        
        # 遍历所有消息以处理图像
        for i, msg in enumerate(request.messages):
            db_content_items = []
            workflow_content_items = []
            
            message_dict = {"role": msg.role}
            
            # Handle string content
            if isinstance(msg.content, str):
                db_messages.append({"role": msg.role, "content": msg.content})
                workflow_messages.append({"role": msg.role, "content": msg.content})
                continue

            # Handle list content
            for item in msg.content:
                if item.type == "text" and item.text:
                    db_content_items.append({"type": "text", "text": item.text})
                    workflow_content_items.append({"type": "text", "text": item.text})
                elif (item.type == "image" or item.type == "image_url" or item.type == "file") and (item.image_url or item.url):
                    # Extract URL string
                    url_val = item.image_url or item.url
                    # Extract URL string if it's a dict
                    url_str = url_val
                    if isinstance(url_str, dict):
                        url_str = url_str.get("url")
                    
                    if not url_str:
                        continue

                    is_image = item.type in ["image", "image_url"]

                    # Check if it's base64 (Upload)
                    if url_str.startswith("data:"):
                        # New upload: Save to disk
                        saved_path = save_base64_file(url_str, item.file_name)
                        if saved_path:
                            # DB: Use path
                            db_item = {"type": item.type, "url": saved_path, "file_name": item.file_name}
                            if is_image:
                                db_item["image_url"] = saved_path # Keep legacy field for images
                            db_content_items.append(db_item)
                            
                            # Workflow: 
                            # If Image -> Use Base64 (for Vision model) + Inject path in text
                            # If File -> Inject path in text
                            
                            sys_msg = f"\n\n[System: {'Image' if is_image else 'File'} uploaded and saved to {saved_path}]"

                            # For CSV/Excel files, extract data structure and preview
                            if not is_image and saved_path:
                                file_ext = os.path.splitext(saved_path)[1].lower()
                                if file_ext in ['.csv', '.xlsx', '.xls']:
                                    try:
                                        import pandas as pd
                                        import numpy as np

                                        # Read the file
                                        if file_ext == '.csv':
                                            df = pd.read_csv(saved_path)
                                        else:
                                            df = pd.read_excel(saved_path)

                                        # Get data structure info
                                        structure_info = []
                                        structure_info.append(f"\n\n=== Data Structure for {item.file_name or 'uploaded file'} ===")
                                        structure_info.append(f"Shape: {df.shape[0]} rows × {df.shape[1]} columns")
                                        structure_info.append(f"\nColumns and Data Types:")
                                        for col in df.columns:
                                            dtype = str(df[col].dtype)
                                            non_null = df[col].count()
                                            structure_info.append(f"  - {col}: {dtype} (non-null: {non_null}/{df.shape[0]})")

                                        # Get first 5 rows
                                        structure_info.append(f"\nFirst 5 rows preview:")
                                        preview_df = df.head(5).replace({np.nan: None})

                                        # Convert to readable format
                                        structure_info.append(preview_df.to_string(index=True))

                                        # Add structure info to system message
                                        sys_msg += "\n" + "\n".join(structure_info)

                                    except Exception as e:
                                        logger.error(f"Failed to extract data structure from {saved_path}: {e}")
                                        sys_msg += f"\n[Note: Could not extract data structure: {str(e)}]"

                            if workflow_content_items and workflow_content_items[-1]["type"] == "text":
                                workflow_content_items[-1]["text"] += sys_msg
                            else:
                                workflow_content_items.insert(0, {"type": "text", "text": sys_msg})

                            if is_image:
                                workflow_content_items.append({"type": "image_url", "image_url": {"url": url_str}})
                    else:
                        # Existing path (from history)
                        # DB: Keep path
                        db_item = {"type": item.type, "url": url_str, "file_name": item.file_name}
                        if is_image:
                             db_item["image_url"] = url_str
                        db_content_items.append(db_item)
                        
                        # Workflow:
                        if is_image:
                             # Re-encode to Base64 for LLM context
                            try:
                                if os.path.exists(url_str):
                                    with open(url_str, "rb") as f:
                                        encoded_string = base64.b64encode(f.read()).decode('utf-8')
                                        # Guess mime
                                        mime = "image/png"
                                        if url_str.endswith(".jpg") or url_str.endswith(".jpeg"): mime = "image/jpeg"
                                        elif url_str.endswith(".webp"): mime = "image/webp"
                                        
                                        base64_url = f"data:{mime};base64,{encoded_string}"
                                        
                                        # Inject path
                                        sys_msg = f"\n\n[System: Image referenced at {url_str}]"
                                        if workflow_content_items and workflow_content_items[-1]["type"] == "text":
                                            workflow_content_items[-1]["text"] += sys_msg
                                        else:
                                            workflow_content_items.insert(0, {"type": "text", "text": sys_msg})

                                        workflow_content_items.append({"type": "image_url", "image_url": {"url": base64_url}})
                                else:
                                    logger.warning(f"Image file not found: {url_str}")
                                    workflow_content_items.append({"type": "text", "text": f"[System: Image missing at {url_str}]"})
                            except Exception as e:
                                logger.error(f"Failed to re-encode image: {e}")
                                workflow_content_items.append({"type": "text", "text": f"[System: Failed to load image at {url_str}]"})
                        else:
                            # File: Just inject path
                             sys_msg = f"\n\n[System: File referenced at {url_str}]"
                             if workflow_content_items and workflow_content_items[-1]["type"] == "text":
                                workflow_content_items[-1]["text"] += sys_msg
                             else:
                                workflow_content_items.insert(0, {"type": "text", "text": sys_msg})

            db_messages.append({"role": msg.role, "content": db_content_items})
            workflow_messages.append({"role": msg.role, "content": workflow_content_items})

        # Save User Message (the last one)
        # We use db_messages[-1] which has paths instead of base64
        if request.messages:
            last_msg = request.messages[-1]
            if last_msg.role == "user":
                last_db_msg = db_messages[-1]
                content_to_save = last_db_msg["content"]
                
                if isinstance(content_to_save, list):
                    content_to_save = json.dumps(content_to_save)
                
                user_message = Message(
                    conversation_id=conversation_id,
                    role=MessageRole.USER,
                    content=content_to_save
                )
                db.add(user_message)
                
                # Update title if it's the first message
                if not conversation.title:
                    if isinstance(last_db_msg["content"], list):
                        text_parts = [item["text"] for item in last_db_msg["content"] if item["type"] == "text" and "text" in item]
                        title_text = " ".join(text_parts) if text_parts else "New Chat"
                        conversation.title = title_text[:50] + "..."
                    else:
                        conversation.title = content_to_save[:50] + "..." if isinstance(content_to_save, str) else "New Chat"
                
                db.commit()

        # Prepare User Context
        user_profile = {
            "tags": user.tags,
            "summary": user.summary
        }
        
        relevant_memories = ""
        last_user_query = ""
        if request.messages:
            last_msg = request.messages[-1]
            if last_msg.role == "user":
                if isinstance(last_msg.content, str):
                    last_user_query = last_msg.content
                elif isinstance(last_msg.content, list):
                    last_user_query = " ".join([item.text for item in last_msg.content if item.type == "text" and item.text])
        
        if last_user_query:
            relevant_memories = await retrieve_user_memories(user.id, last_user_query)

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
                    workflow_messages, # Use the prepared workflow messages
                    user_profile=user_profile,
                    relevant_memories=relevant_memories,
                    debug=request.debug,
                    deep_thinking_mode=request.deep_thinking_mode,
                    search_before_planning=request.search_before_planning,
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
                         
                         # Trigger memory processing
                         full_history = workflow_messages.copy()
                         if report_content:
                             full_history.append({"role": "assistant", "content": report_content})
                         
                         asyncio.create_task(process_user_memory(user.id, user.username, full_history))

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


