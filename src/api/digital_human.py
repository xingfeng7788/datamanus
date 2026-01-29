import json
import logging
import base64
import re
import asyncio
from typing import Dict, List, Any, Optional, Union
from fastapi import APIRouter, HTTPException, Request, UploadFile, File, Form, Depends
from pydantic import BaseModel
from starlette.responses import StreamingResponse

from src.service.audio_service import text_to_speech, speech_to_text
from src.service.workflow_service import run_agent_workflow
from src.database import get_db
from src.models.user import User
from src.models.chat import Conversation, Message, MessageRole
from src.api.dependencies import get_current_user
from src.utils.datetime_utils import get_cst_now
from src.service.memory_service import process_user_memory, retrieve_user_memories

from src.utils.protocol import (
    EVENT_TYPE, 
    eventStreamResponse, 
    eventStreamDone, 
    eventStreamError, 
    eventStreamThink, 
    eventStreamText, 
    eventStreamConversationId, 
    eventStreamAudio,
    eventStreamMessageId,
    eventStreamTask
)


logger = logging.getLogger(__name__)

router = APIRouter()

# Map agent names to friendly TTS text
AGENT_TTS_MAP = {
    "planner": "正在规划任务目标",
    "researcher": "正在进行网络搜索",
    "browser": "正在浏览网页内容",
    "coder": "正在编写代码",
    "data_analyst": "正在分析数据",
    "supervisor": "正在评估结果",
    "coordinator": "正在协调任务",
    "vision": "正在视觉分析",
    "knowledge": "正在查询知识库",
    "file_manager": "正在管理文件",
    "file_analyst": "正在分析文件"
}


class AgentEngineInput(BaseModel):
    engine: str = "default"
    config: Dict = {}
    data: str
    conversation_id: Optional[str] = ""


def split_sentences(text: str):
    """
    Splits text into sentences based on punctuation, returning a list of complete sentences
    and the remaining incomplete buffer.
    """
    # Define sentence delimiters (both English and Chinese)
    # . ? ! 。 ？ ！ and newlines
    delimiters = r'[.?!。？！\n]+'
    
    matches = list(re.finditer(delimiters, text))
    if not matches:
        return [], text
        
    last_match = matches[-1]
    end_pos = last_match.end()
    
    # The part that is fully complete
    complete_part = text[:end_pos]
    remaining_part = text[end_pos:]
    
    sentences = []
    start = 0
    for m in matches:
        end = m.end()
        s = text[start:end].strip()
        if s:
            sentences.append(s)
        start = end
        
    return sentences, remaining_part







@router.post("/adh/agent/v0/engine")
async def api_digital_human_stream(
    request: AgentEngineInput, 
    req: Request,
    user: User = Depends(get_current_user)
):
    """
    Specialized stream for Digital Human, integrated with LangGraph.
    """
    # 1. Setup DB Session
    db = next(get_db())

    # ... (DB setup and history loading logic remains the same) ...
    # ... (skipping lines 168-245 for brevity in instruction, assuming context is preserved) ...
    # 2. Manage Conversation & 3. Load History & 4. Add Current Message & 5. Prepare Context 
    # (These parts are fine, focusing on event_generator)

    # 1. Setup DB Session
    db = next(get_db())

    # 2. Manage Conversation
    conversation_id = None
    if request.conversation_id and request.conversation_id.isdigit():
        conversation_id = int(request.conversation_id)
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id, 
            Conversation.user_id == user.id
        ).first()
        if not conversation:
            # Create new if invalid ID for this user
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

    # 3. Load History (Last 10 messages)
    history_messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.desc()).limit(10).all()
    history_messages.reverse()

    workflow_messages = []
    for msg in history_messages:
        # For assistant messages, prefer the 'report' field which contains the clean answer
        if msg.role == "assistant" and msg.report:
            workflow_messages.append({"role": msg.role, "content": msg.report})
            continue

        # For user messages or assistant messages without report (legacy/error), parse content
        content = msg.content
        try:
            if isinstance(content, str) and (content.startswith("[") or content.startswith("{")):
                content_json = json.loads(content)
                # Sanitize list content
                if isinstance(content_json, list):
                    sanitized_content = []
                    for item in content_json:
                        if isinstance(item, dict):
                            # Skip execution events (which usually have 'event' key) if we are falling back to content
                            if "event" in item:
                                continue

                            if "type" not in item:
                                if "text" in item:
                                    item["type"] = "text"
                                    sanitized_content.append(item)
                            else:
                                sanitized_content.append(item)
                        elif isinstance(item, str):
                            sanitized_content.append({"type": "text", "text": item})
                    if sanitized_content:
                        workflow_messages.append({"role": msg.role, "content": sanitized_content})
                else:
                    if content_json:
                        workflow_messages.append({"role": msg.role, "content": content_json})
            else:
                if content:
                    workflow_messages.append({"role": msg.role, "content": content})
        except:
             if content:
                workflow_messages.append({"role": msg.role, "content": content})

    # 4. Add Current Message
    current_content = [{"type": "text", "text": request.data}]
    workflow_messages.append({"role": "user", "content": current_content})
    
    # Save User Message to DB immediately
    user_message = Message(
        conversation_id=conversation_id,
        role=MessageRole.USER,
        content=json.dumps(current_content)
    )
    db.add(user_message)
    if not conversation.title:
         conversation.title = request.data[:50] + "..."
    db.commit()

    # 5. Prepare Context
    user_profile = {
        "tags": user.tags,
        "summary": user.summary
    }
    relevant_memories = await retrieve_user_memories(user.id, request.data)

    async def event_generator():
        content_buffer = ""
        execution_events = []
        report_content = ""
        current_agent = None
        
        try:
            # Send Conversation ID
            yield eventStreamConversationId(str(conversation_id))
            
            # Run Workflow
            # Extract config options
            deep_thinking = request.config.get("deep_thinking_mode", False)
            search_first = request.config.get("search_before_planning", False)
            tts_engine = request.config.get("tts_engine")
            tts_voice = request.config.get("tts_voice")
            
            async for event in run_agent_workflow(
                workflow_messages,
                user_profile=user_profile,
                relevant_memories=relevant_memories,
                debug=False, # Force debug off for Digital Human to avoid noise
                deep_thinking_mode=deep_thinking,
                search_before_planning=search_first
            ):
                if await req.is_disconnected():
                    break
                
                execution_events.append(event)
                event_type = event.get("event")
                
                # Stream Workflow Events for Frontend Visualization
                if event_type in ["start_of_workflow", "start_of_agent", "end_of_agent", "tool_call", "tool_call_result"]:
                    yield eventStreamTask(json.dumps(event))
                
                if event_type == "start_of_agent":
                    agent_name = event["data"].get("agent_name")
                    current_agent = agent_name
                    
                    # TTS for Step Execution
                    tts_text = AGENT_TTS_MAP.get(agent_name)
                    if tts_text:
                        try:
                            audio = await text_to_speech(tts_text, voice=tts_voice, engine=tts_engine)
                            if audio:
                                yield eventStreamAudio(base64.b64encode(audio).decode("utf-8"))
                        except Exception as e:
                            logger.error(f"TTS generation error for step {agent_name}: {e}")

                # We only care about the message content for TTS and display
                elif event_type == "message":
                     # Stream message event as task for visualization update (e.g. streaming thinking)
                     yield eventStreamTask(json.dumps(event))

                     data = event["data"]
                     if isinstance(data, dict):
                         delta = data.get("delta", {})
                         content = delta.get("content", "")
                         reasoning_content = delta.get("reasoning_content", "")
                         message_id = data.get("message_id")

                         if message_id:
                             yield eventStreamMessageId(str(message_id))
                         
                         if reasoning_content:
                             yield eventStreamThink(reasoning_content)

                         if content:
                            # Only stream text to the main chat bubble (and TTS) if it's from a user-facing agent
                            if current_agent in ["reporter", "coordinator"]:
                                yield eventStreamText(content)
                                report_content += content
                                content_buffer += content
                                
                                # TTS Processing
                                sentences, content_buffer = split_sentences(content_buffer)
                                for s in sentences:
                                    try:
                                        audio = await text_to_speech(s, voice=tts_voice, engine=tts_engine)
                                        if audio:
                                            yield eventStreamAudio(base64.b64encode(audio).decode("utf-8"))
                                    except Exception as e:
                                        logger.error(f"TTS generation error: {e}")

            # Process remaining buffer for TTS
            if content_buffer.strip():
                try:
                    audio = await text_to_speech(content_buffer, voice=tts_voice, engine=tts_engine)
                    if audio:
                        yield eventStreamAudio(base64.b64encode(audio).decode("utf-8"))
                except Exception as e:
                    logger.error(f"Final TTS generation error: {e}")
            
            yield eventStreamDone()

        except Exception as e:
            logger.error(f"Digital Human stream error: {e}")
            yield eventStreamError(str(e))
        finally:
             # Save Assistant Message
             if execution_events:
                 try:
                     assistant_message = Message(
                        conversation_id=conversation_id,
                        role=MessageRole.ASSISTANT,
                        content=json.dumps(execution_events, ensure_ascii=False),
                        report=report_content if report_content else None
                     )
                     db.add(assistant_message)
                     db.commit()
                     
                     # Memory Processing
                     full_history = workflow_messages.copy()
                     if report_content:
                         full_history.append({"role": "assistant", "content": report_content})
                     asyncio.create_task(process_user_memory(user.id, user.username, full_history))

                 except Exception as e:
                     logger.error(f"Failed to save assistant message: {e}")
                     db.rollback()
             db.close()

    return StreamingResponse(event_generator(), media_type="text/event-stream")