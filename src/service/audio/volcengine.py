import base64
import gzip
import json
import logging
import uuid
import asyncio
import time
from typing import Optional
import httpx
from src.service.audio.base import ASRProvider, TTSProvider
from src.config.env import VOLC_APP_ID, VOLC_ACCESS_KEY, VOLC_ASR_CLUSTER, VOLC_TTS_VOICE

logger = logging.getLogger(__name__)

class VolcengineASR(ASRProvider):
    def __init__(self):
        self.appid = VOLC_APP_ID
        self.access_token = VOLC_ACCESS_KEY
        self.cluster = VOLC_ASR_CLUSTER
        # Use v3 BigModel Flash (Turbo) endpoint for synchronous recognition
        self.service_url = 'https://openspeech.bytedance.com/api/v3/auc/bigmodel/recognize/flash'

    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        if not self.appid or not self.access_token:
            logger.error("Volcengine ASR credentials missing")
            return None

        task_id = str(uuid.uuid4())
        headers = {
            "X-Api-App-Key": self.appid,
            "X-Api-Access-Key": self.access_token,
            "X-Api-Resource-Id": "volc.bigasr.auc_turbo",
            "X-Api-Request-Id": task_id,
            "X-Api-Sequence": "-1"
        }

        try:
            # Flash endpoint payload following reference
            request = {
                "user": {
                    "uid": self.appid
                },
                "audio": {
                    "format": format,
                    "data": base64.b64encode(audio_data).decode('utf-8')
                },
                "request": {
                    "model_name": "bigmodel",
                    "enable_itn": True,
                    "enable_punc": True,
                    "enable_ddc": True,
                }
            }

            async with httpx.AsyncClient() as client:
                r = await client.post(self.service_url, json=request, headers=headers, timeout=60.0)
                
                status_code = r.headers.get("X-Api-Status-Code")
                logid = r.headers.get("X-Tt-Logid")
                
                if status_code == "20000000":
                    res_json = r.json()
                    result = res_json.get('result', {})
                    text = result.get('text', '')
                    # If text is empty, try joining utterances
                    if not text:
                        utterances = result.get('utterances', [])
                        text = "".join([u.get('text', '') for u in utterances])
                    
                    logger.info(f"Volcengine ASR SUCCESS! logid: {logid}")
                    return text
                else:
                    message = r.headers.get('X-Api-Message')
                    logger.error(f"Volcengine ASR FAILED! code: {status_code}, logid: {logid}, message: {message}")
                    return None
                        
        except Exception as e:
            logger.error(f"Volcengine ASR failed: {e}")
            return None

class VolcengineTTS(TTSProvider):
    def __init__(self):
        self.appid = VOLC_APP_ID
        self.access_token = VOLC_ACCESS_KEY
        self.voice = VOLC_TTS_VOICE

    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        if not self.appid or not self.access_token:
            logger.error("Volcengine TTS credentials missing")
            return None

        url = "https://openspeech.bytedance.com/api/v1/tts"
        headers = {
            "Authorization": f"Bearer; {self.access_token}",
            "Content-Type": "application/json",
        }
        
        request_body = {
            "app": {
                "appid": self.appid,
                "token": self.access_token,
                "cluster": "volcano_tts",
            },
            "user": {
                "uid": "datamanus_agent"
            },
            "audio": {
                "voice_type": voice or self.voice,
                "encoding": "mp3",
                "speed_ratio": 1.0,
                "volume_ratio": 1.0,
                "pitch_ratio": 1.0,
            },
            "request": {
                "reqid": str(uuid.uuid4()),
                "text": text,
                "text_type": "plain",
                "operation": "query",
            }
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, headers=headers, json=request_body)
                if response.status_code != 200:
                    logger.error(f"Volcengine TTS API error: {response.status_code} {response.text}")
                    return None
                
                res_json = response.json()
                if res_json.get("code") != 3000:
                    logger.error(f"Volcengine TTS error: {res_json}")
                    return None
                
                data = res_json.get("data")
                if data:
                    return base64.b64decode(data)
                return None
        except Exception as e:
            logger.error(f"Volcengine TTS failed: {e}")
            return None