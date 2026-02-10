"""
火山引擎语音识别(ASR)和语音合成(TTS)服务
文档: 
- ASR: https://www.volcengine.com/docs/6561/1631584
- TTS: https://www.volcengine.com/docs/6561/79820
"""

import base64
import logging
import uuid
from typing import Optional
import httpx
from src.service.audio.base import ASRProvider, TTSProvider
from src.config.env import VOLC_APP_ID, VOLC_ACCESS_KEY, VOLC_SECRET_KEY, VOLC_ASR_CLUSTER, VOLC_TTS_VOICE

logger = logging.getLogger(__name__)


class VolcengineASR(ASRProvider):
    """
    火山引擎语音识别服务 - 大模型录音文件极速版
    使用 /api/v3/auc/bigmodel/recognize/flash 接口
    """
    
    def __init__(self):
        self.appid = VOLC_APP_ID
        self.access_key = VOLC_ACCESS_KEY
        self.secret_key = VOLC_SECRET_KEY
        self.cluster = VOLC_ASR_CLUSTER or "volc_auc_common"
        self.service_url = 'https://openspeech.bytedance.com/api/v3/auc/bigmodel/recognize/flash'

    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        if not self.appid or not self.access_key:
            logger.error("Volcengine ASR credentials missing (VOLC_APP_ID or VOLC_ACCESS_KEY)")
            return None

        request_id = str(uuid.uuid4())
        
        headers = {
            "Content-Type": "application/json",
            "X-Api-App-Key": self.appid,
            "X-Api-Access-Key": self.access_key,
            "X-Api-Resource-Id": "volc.bigasr.auc_turbo",
            "X-Api-Request-Id": request_id,
            "X-Api-Sequence": "-1",
        }

        audio_base64 = base64.b64encode(audio_data).decode('utf-8')

        request_body = {
            "user": {
                "uid": self.appid
            },
            "audio": {
                "data": audio_base64
            },
            "request": {
                "model_name": "bigmodel",
                "enable_itn": True,
                "enable_punc": True,
            }
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.service_url,
                    json=request_body,
                    headers=headers,
                    timeout=60.0
                )
                
                status_code = response.headers.get("X-Api-Status-Code", "")
                message = response.headers.get("X-Api-Message", "")
                logid = response.headers.get("X-Tt-Logid", "")
                
                if status_code == "20000000":
                    res_json = response.json()
                    result = res_json.get("result", {})
                    text = result.get("text", "")
                    
                    if not text:
                        utterances = result.get("utterances", [])
                        text = "".join([u.get("text", "") for u in utterances])
                    
                    logger.info(f"Volcengine ASR success, request_id: {request_id}, logid: {logid}")
                    return text
                else:
                    logger.error(f"Volcengine ASR error: status_code={status_code}, message={message}, logid={logid}")
                    try:
                        res_json = response.json()
                        logger.error(f"Volcengine ASR response: {res_json}")
                    except:
                        logger.error(f"Volcengine ASR response text: {response.text}")
                    return None
                        
        except Exception as e:
            logger.error(f"Volcengine ASR failed: {e}")
            return None


class VolcengineTTS(TTSProvider):
    """
    火山引擎语音合成服务
    使用 /api/v1/tts 接口
    """
    
    def __init__(self):
        self.appid = VOLC_APP_ID
        self.access_key = VOLC_ACCESS_KEY
        self.secret_key = VOLC_SECRET_KEY
        self.voice = VOLC_TTS_VOICE or "BV001_streaming"
        self.service_url = "https://openspeech.bytedance.com/api/v1/tts"

    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        if not self.appid or not self.access_key:
            logger.error("Volcengine TTS credentials missing (VOLC_APP_ID or VOLC_ACCESS_KEY)")
            return None

        request_id = str(uuid.uuid4())
        use_voice = voice or self.voice
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer;{self.access_key}",
        }
        
        request_body = {
            "app": {
                "appid": self.appid,
                "token": self.access_key,
                "cluster": "volcano_tts",
            },
            "user": {
                "uid": "datamanus_user"
            },
            "audio": {
                "voice_type": use_voice,
                "encoding": "mp3",
                "speed_ratio": 1.0,
                "volume_ratio": 1.0,
                "pitch_ratio": 1.0,
            },
            "request": {
                "reqid": request_id,
                "text": text,
                "text_type": "plain",
                "operation": "query",
                "with_frontend": 1,
                "frontend_type": "unitTson",
            }
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.service_url,
                    headers=headers,
                    json=request_body,
                    timeout=30.0
                )
                
                if response.status_code != 200:
                    logger.error(f"Volcengine TTS HTTP error: {response.status_code} - {response.text}")
                    return None
                
                res_json = response.json()
                code = res_json.get("code")
                
                if code == 3000:
                    data = res_json.get("data")
                    if data:
                        audio_bytes = base64.b64decode(data)
                        logger.info(f"Volcengine TTS success, request_id: {request_id}, audio_size: {len(audio_bytes)}")
                        return audio_bytes
                    else:
                        logger.error("Volcengine TTS: No audio data in response")
                        return None
                else:
                    message = res_json.get("message", "Unknown error")
                    logger.error(f"Volcengine TTS error: code={code}, message={message}")
                    return None
                    
        except Exception as e:
            logger.error(f"Volcengine TTS failed: {e}")
            return None
