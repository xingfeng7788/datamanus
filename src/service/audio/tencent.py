import base64
import hashlib
import hmac
import json
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Optional
import httpx
from src.service.audio.base import ASRProvider, TTSProvider
from src.config.env import TENCENT_SECRET_ID, TENCENT_SECRET_KEY, TENCENT_REGION

logger = logging.getLogger(__name__)

class TencentASR(ASRProvider):
    API_URL = "https://asr.tencentcloudapi.com"
    API_VERSION = "2019-06-14"
    
    def __init__(self):
        self.secret_id = TENCENT_SECRET_ID
        self.secret_key = TENCENT_SECRET_KEY
        self.region = TENCENT_REGION

    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        if not self.secret_id or not self.secret_key:
            logger.error("Tencent ASR credentials missing")
            return None

        try:
            # Tencent ASR supports pcm, wav, mp3
            voice_format = format.lower()
            if voice_format not in ["pcm", "wav", "mp3"]:
                logger.warning(f"Tencent ASR may not support {voice_format}, defaulting to mp3 metadata but sending raw data")
                voice_format = "mp3"

            base64_audio = base64.b64encode(audio_data).decode("utf-8")
            
            request_body = {
                "ProjectId": 0,
                "SubServiceType": 2,  # 一句话识别
                "EngSerViceType": "16k_zh" if sample_rate == 16000 else "8k_zh",
                "SourceType": 1,
                "VoiceFormat": voice_format,
                "Data": base64_audio,
                "DataLen": len(audio_data),
            }
            body_str = json.dumps(request_body)
            
            timestamp = str(int(time.time()))
            authorization = self._get_auth(body_str, timestamp)
            
            headers = {
                "Content-Type": "application/json; charset=utf-8",
                "Host": "asr.tencentcloudapi.com",
                "Authorization": authorization,
                "X-TC-Action": "SentenceRecognition",
                "X-TC-Version": self.API_VERSION,
                "X-TC-Timestamp": timestamp,
                "X-TC-Region": self.region,
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(self.API_URL, headers=headers, content=body_str)
                if response.status_code != 200:
                    logger.error(f"Tencent ASR API error: {response.status_code} {response.text}")
                    return None
                
                res_json = response.json()
                if "Response" in res_json and "Error" in res_json["Response"]:
                    logger.error(f"Tencent ASR error: {res_json['Response']['Error']}")
                    return None
                
                return res_json.get("Response", {}).get("Result")

        except Exception as e:
            logger.error(f"Tencent ASR failed: {e}")
            return None

    def _get_auth(self, request_body: str, timestamp: str) -> str:
        now = datetime.fromtimestamp(int(timestamp), tz=timezone.utc)
        date = now.strftime("%Y-%m-%d")
        service = "asr"
        host = "asr.tencentcloudapi.com"
        action = "SentenceRecognition"
        algorithm = "TC3-HMAC-SHA256"
        signed_headers = "content-type;host;x-tc-action"
        
        canonical_uri = "/"
        canonical_query_string = ""
        canonical_headers = f"content-type:application/json; charset=utf-8\nhost:{host}\nx-tc-action:{action.lower()}\n"
        payload_hash = hashlib.sha256(request_body.encode("utf-8")).hexdigest()
        canonical_request = f"POST\n{canonical_uri}\n{canonical_query_string}\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
        
        credential_scope = f"{date}/{service}/tc3_request"
        hashed_canonical_request = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        string_to_sign = f"{algorithm}\n{timestamp}\n{credential_scope}\n{hashed_canonical_request}"
        
        def sign(key, msg):
            return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()
        
        secret_date = sign(("TC3" + self.secret_key).encode("utf-8"), date)
        secret_service = sign(secret_date, service)
        secret_signing = sign(secret_service, "tc3_request")
        signature = hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
        
        return f"{algorithm} Credential={self.secret_id}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}"

class TencentTTS(TTSProvider):
    API_URL = "https://tts.tencentcloudapi.com"
    API_VERSION = "2019-08-23"

    def __init__(self):
        self.secret_id = TENCENT_SECRET_ID
        self.secret_key = TENCENT_SECRET_KEY
        self.region = TENCENT_REGION

    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        if not self.secret_id or not self.secret_key:
            logger.error("Tencent TTS credentials missing")
            return None

        try:
            # Default voice: 0-云小微, 1-云小雅, etc. or specific IDs
            voice_type = int(voice) if voice and voice.isdigit() else 101001 # 默认 智逍遥
            
            request_body = {
                "Text": text,
                "SessionId": str(uuid.uuid4()),
                "VoiceType": voice_type,
                "ModelType": 1,
                "Codec": "mp3",
                "SampleRate": 16000,
            }
            body_str = json.dumps(request_body)
            
            timestamp = str(int(time.time()))
            authorization = self._get_auth(body_str, timestamp)
            
            headers = {
                "Content-Type": "application/json; charset=utf-8",
                "Host": "tts.tencentcloudapi.com",
                "Authorization": authorization,
                "X-TC-Action": "TextToVoice",
                "X-TC-Version": self.API_VERSION,
                "X-TC-Timestamp": timestamp,
                "X-TC-Region": self.region,
            }

            async with httpx.AsyncClient() as client:
                response = await client.post(self.API_URL, headers=headers, content=body_str)
                if response.status_code != 200:
                    logger.error(f"Tencent TTS API error: {response.status_code} {response.text}")
                    return None
                
                res_json = response.json()
                if "Response" in res_json and "Error" in res_json["Response"]:
                    logger.error(f"Tencent TTS error: {res_json['Response']['Error']}")
                    return None
                
                audio_content = res_json.get("Response", {}).get("Audio")
                if audio_content:
                    return base64.b64decode(audio_content)
                return None

        except Exception as e:
            logger.error(f"Tencent TTS failed: {e}")
            return None

    def _get_auth(self, request_body: str, timestamp: str) -> str:
        now = datetime.fromtimestamp(int(timestamp), tz=timezone.utc)
        date = now.strftime("%Y-%m-%d")
        service = "tts"
        host = "tts.tencentcloudapi.com"
        action = "TextToVoice"
        algorithm = "TC3-HMAC-SHA256"
        signed_headers = "content-type;host;x-tc-action"
        
        canonical_uri = "/"
        canonical_query_string = ""
        canonical_headers = f"content-type:application/json; charset=utf-8\nhost:{host}\nx-tc-action:{action.lower()}\n"
        payload_hash = hashlib.sha256(request_body.encode("utf-8")).hexdigest()
        canonical_request = f"POST\n{canonical_uri}\n{canonical_query_string}\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
        
        credential_scope = f"{date}/{service}/tc3_request"
        hashed_canonical_request = hashlib.sha256(canonical_request.encode("utf-8")).hexdigest()
        string_to_sign = f"{algorithm}\n{timestamp}\n{credential_scope}\n{hashed_canonical_request}"
        
        def sign(key, msg):
            return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()
        
        secret_date = sign(("TC3" + self.secret_key).encode("utf-8"), date)
        secret_service = sign(secret_date, service)
        secret_signing = sign(secret_service, "tc3_request")
        signature = hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
        
        return f"{algorithm} Credential={self.secret_id}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}"
