import json
import logging
import base64
import re
import asyncio
from typing import Dict, List, Any, Optional, Union
from fastapi import APIRouter, HTTPException, Request, UploadFile, File, Form, Depends
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from src.service.audio_service import text_to_speech, speech_to_text
from src.agents.llm import get_llm_by_type
from digitalHuman.protocol import (
    EVENT_TYPE, 
    eventStreamResponse, 
    eventStreamDone, 
    eventStreamError, 
    eventStreamThink, 
    eventStreamText, 
    eventStreamConversationId, 
    eventStreamAudio
)

logger = logging.getLogger(__name__)

router = APIRouter()

# Digital Human Models
class ASREngineInput(BaseModel):
    engine: str = "default"
    config: Dict = {}
    data: Optional[str] = None

class TTSEngineInput(BaseModel):
    engine: str = "default"
    config: Dict = {}
    data: str

class AgentEngineInput(BaseModel):
    engine: str = "default"
    config: Dict = {}
    data: str
    conversation_id: Optional[str] = ""

def split_sentences(text: str):
    """
    Splits text into sentences based on common punctuation.
    Returns a list of complete sentences and the remaining text.
    """
    parts = re.split(r'(?<=[。！？\.!?])', text)
    if len(parts) > 1:
        full_sentences = [p.strip() for p in parts[:-1] if p.strip()]
        remainder = parts[-1]
        return full_sentences, remainder
    return [], text

# ... (ASR and TTS APIs remain the same)

@router.get("/adh/asr/v0/engine")
async def api_asr_get_list():
    return {"code": 0, "message": "SUCCESS", "data": [{"name": "dashscope", "type": "ASR", "infer_type": "normal", "desc": "Alibaba DashScope ASR"}]}

@router.get("/adh/asr/v0/engine/default")
async def api_asr_get_default():
    return {"code": 0, "message": "SUCCESS", "data": {"name": "dashscope"}}

@router.get("/adh/asr/v0/engine/{engine}")
async def api_asr_get_config(engine: str):
    return {"code": 0, "message": "SUCCESS", "data": []}

@router.post("/adh/asr/v0/engine/file")
async def api_asr_infer_file(
    file: UploadFile = File(...),
    engine: str = Form("default"),
    config: str = Form("{}"),
):
    try:
        content = await file.read()
        text = await speech_to_text(content)
        if text:
            return {"code": 0, "message": "SUCCESS", "data": text}
        else:
            return {"code": -1, "message": "ASR failed", "data": ""}
    except Exception as e:
        logger.error(f"ASR error: {e}")
        return {"code": -1, "message": str(e), "data": ""}

# =========================== TTS APIs ===========================

@router.get("/adh/tts/v0/engine")
async def api_tts_get_list():
    return {"code": 0, "message": "SUCCESS", "data": [{"name": "dashscope", "type": "TTS", "infer_type": "normal", "desc": "Alibaba DashScope TTS"}]}

@router.get("/adh/tts/v0/engine/default")
async def api_tts_get_default():
    return {"code": 0, "message": "SUCCESS", "data": {"name": "dashscope"}}

@router.get("/adh/tts/v0/engine/{engine}/voice")
async def api_tts_get_voice(engine: str):
    return {"code": 0, "message": "SUCCESS", "data": [{"name": "longxiaochun", "gender": "FEMALE"}, {"name": "longxiaonuo", "gender": "FEMALE"}]}

@router.get("/adh/tts/v0/engine/{engine}")
async def api_tts_get_config(engine: str):
    return {"code": 0, "message": "SUCCESS", "data": [{"name": "voice", "type": "string", "default": "longxiaochun", "required": True, "choices": ["longxiaochun", "longxiaonuo"]}]}

@router.post("/adh/tts/v0/engine")
async def api_tts_infer(request: TTSEngineInput):
    try:
        voice = request.config.get("voice", "longxiaochun")
        audio_content = await text_to_speech(request.data, voice=voice)
        if audio_content:
            base64_audio = base64.b64encode(audio_content).decode("utf-8")
            return {
                "code": 0, 
                "message": "SUCCESS", 
                "data": base64_audio,
                "sampleRate": 16000,
                "sampleWidth": 2
            }
        else:
            return {"code": -1, "message": "TTS failed", "data": None}
    except Exception as e:
        logger.error(f"TTS error: {e}")
        return {"code": -1, "message": str(e), "data": None}

# =========================== Agent APIs ===========================

@router.get("/adh/agent/v0/engine")
async def api_agent_get_list():
    return {"code": 0, "message": "SUCCESS", "data": [{"name": "datamanus", "type": "AGENT", "infer_type": "stream", "desc": "DataManus Agent"}]}

@router.get("/adh/agent/v0/engine/default")
async def api_agent_get_default():
    return {"code": 0, "message": "SUCCESS", "data": {"name": "datamanus"}}

@router.get("/adh/agent/v0/engine/{engine}")
async def api_agent_get_config(engine: str):
    return {"code": 0, "message": "SUCCESS", "data": []}

from fastapi.responses import StreamingResponse

# ... (inside api_digital_human_stream)
@router.post("/adh/agent/v0/engine")
async def api_digital_human_stream(request: AgentEngineInput, req: Request):
    """
    Specialized stream for Digital Human.
    Absolute minimum: direct LLM stream with audio splitting. No DB, no history.
    """
    # Use basic LLM for simple chat
    llm = get_llm_by_type("basic")

    async def event_generator():
        content_buffer = ""
        
        try:
            # Send a dummy conversation ID to satisfy frontend protocol
            yield eventStreamConversationId("simple-chat")
            
            # Simple chat with LLM (single message, no context)
            messages = [{"role": "user", "content": request.data}]
            
            async for chunk in llm.astream(messages):
                if await req.is_disconnected():
                    break
                
                content = chunk.content
                if content:
                    yield eventStreamText(content)
                    content_buffer += content
                    sentences, content_buffer = split_sentences(content_buffer)
                    for s in sentences:
                        audio = await text_to_speech(s)
                        if audio:
                            yield eventStreamAudio(base64.b64encode(audio).decode("utf-8"))

            # Process remainder
            if content_buffer.strip():
                audio = await text_to_speech(content_buffer)
                if audio:
                    yield eventStreamAudio(base64.b64encode(audio).decode("utf-8"))
            
            yield eventStreamDone()

        except Exception as e:
            logger.error(f"Digital Human stream error: {e}")
            yield eventStreamError(str(e))

    return StreamingResponse(event_generator(), media_type="text/event-stream")
