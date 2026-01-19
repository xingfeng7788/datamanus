import logging
import json
import base64
import os
from typing import Dict, List, Any, Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from pydantic import BaseModel

from src.config.env import ASR_ENGINE
from src.service.audio_service import speech_to_text
from src.models.user import User
from src.api.dependencies import get_current_user
from src.utils.protocol import (
    RESPONSE_CODE, 
    ENGINE_TYPE, 
    INFER_TYPE, 
    AUDIO_TYPE
)

logger = logging.getLogger(__name__)

router = APIRouter()

class ASRInferInput(BaseModel):
    engine: str
    config: Dict[str, Any]
    data: str  # Base64 encoded audio
    type: str = "wav"
    sampleRate: int = 16000
    sampleWidth: int = 2

@router.get("/adh/asr/v0/engine")
async def api_asr_get_list(user: User = Depends(get_current_user)):
    return {
        "code": RESPONSE_CODE.OK,
        "data": [
            {
                "name": "dashscope",
                "type": ENGINE_TYPE.ASR,
                "infer_type": INFER_TYPE.NORMAL,
                "desc": "Aliyun DashScope ASR",
                "meta": {
                    "official": "https://help.aliyun.com/document_detail/2712536.html",
                    "configuration": "",
                    "tips": "",
                    "fee": "Free"
                }
            }
        ],
        "message": "success"
    }

@router.get("/adh/asr/v0/engine/default")
async def api_asr_get_default(user: User = Depends(get_current_user)):
    return {
        "code": RESPONSE_CODE.OK,
        "data": {
            "name": "dashscope",
            "type": ENGINE_TYPE.ASR,
            "infer_type": INFER_TYPE.NORMAL,
            "desc": "Aliyun DashScope ASR",
            "meta": {
                "official": "https://help.aliyun.com/document_detail/2712536.html",
                "configuration": "",
                "tips": "",
                "fee": "Free"
            }
        },
        "message": "success"
    }

@router.get("/adh/asr/v0/engine/{engine}")
async def api_asr_get_config(engine: str, user: User = Depends(get_current_user)):
    return {
        "code": RESPONSE_CODE.OK,
        "data": [],
        "message": "success"
    }

@router.post("/adh/asr/v0/engine")
async def api_asr_infer(
    input_data: ASRInferInput,
    user: User = Depends(get_current_user)
):
    try:
        audio_bytes = base64.b64decode(input_data.data)
        text = await speech_to_text(audio_bytes, format=input_data.type, engine=input_data.engine)
        return {
            "code": RESPONSE_CODE.OK,
            "data": text or "",
            "message": "success"
        }
    except Exception as e:
        logger.error(f"ASR inference failed: {e}")
        return {
            "code": RESPONSE_CODE.OK,
            "data": "",
            "message": str(e)
        }

@router.post("/adh/asr/v0/engine/file")
async def api_asr_infer_file(
    file: UploadFile = File(...),
    engine: str = ASR_ENGINE,
    config: str = Form("{}"),
    type: str = Form("mp3"),
    sampleRate: str = Form("16000"),
    sampleWidth: str = Form("2"),
    user: User = Depends(get_current_user)
):
    try:
        audio_bytes = await file.read()
        text = await speech_to_text(audio_bytes, format=type, engine=engine)
        return {
            "code": RESPONSE_CODE.OK,
            "data": text or "",
            "message": "success"
        }
    except Exception as e:
        logger.error(f"ASR file inference failed: {e}")
        return {
            "code": RESPONSE_CODE.OK,
            "data": "",
            "message": str(e)
        }
