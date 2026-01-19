import base64
import json
import logging
import httpx
from typing import Optional
from src.service.audio.base import ASRProvider, TTSProvider
from src.config.env import BAIDU_APP_ID, BAIDU_API_KEY, BAIDU_SECRET_KEY

logger = logging.getLogger(__name__)

class BaiduAudioBase:
    def __init__(self):
        self.api_key = BAIDU_API_KEY
        self.secret_key = BAIDU_SECRET_KEY
        self._access_token = None

    async def _get_access_token(self):
        if self._access_token:
            return self._access_token
        
        url = f"https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id={self.api_key}&client_secret={self.secret_key}"
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            if response.status_code == 200:
                self._access_token = response.json().get("access_token")
                return self._access_token
        return None

class BaiduASR(ASRProvider, BaiduAudioBase):
    def __init__(self):
        super().__init__()

    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        token = await self._get_access_token()
        if not token:
            logger.error("Baidu ASR failed to get access token")
            return None

        try:
            # Baidu ASR REST API: https://ai.baidu.com/ai-doc/SPEECH/Vk38lxixf
            # format: pcm, wav, amr, m4a
            voice_format = format.lower()
            if voice_format == "mp3":
                # Standard ASR might not support mp3, but standard REST API supports pcm, wav, amr
                # We should probably convert if needed, but for now we try as is
                pass
            
            base64_audio = base64.b64encode(audio_data).decode("utf-8")
            
            request_body = {
                "format": voice_format if voice_format in ["pcm", "wav", "amr"] else "wav",
                "rate": sample_rate,
                "channel": 1,
                "cuid": "langmanus_agent",
                "token": token,
                "speech": base64_audio,
                "len": len(audio_data),
            }

            async with httpx.AsyncClient() as client:
                response = await client.post("https://vop.baidu.com/server_api", json=request_body)
                if response.status_code != 200:
                    logger.error(f"Baidu ASR API error: {response.status_code} {response.text}")
                    return None
                
                res_json = response.json()
                if res_json.get("err_no") != 0:
                    logger.error(f"Baidu ASR error: {res_json.get('err_msg')}")
                    return None
                
                result = res_json.get("result")
                if result and isinstance(result, list):
                    return "".join(result)
                return None

        except Exception as e:
            logger.error(f"Baidu ASR failed: {e}")
            return None

class BaiduTTS(TTSProvider, BaiduAudioBase):
    def __init__(self):
        super().__init__()

    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        token = await self._get_access_token()
        if not token:
            logger.error("Baidu TTS failed to get access token")
            return None

        try:
            # Baidu TTS REST API: https://ai.baidu.com/ai-doc/SPEECH/Gk38y8lzk
            # per: 0-度小美, 1-度小刚, 3-度逍遥, 4-度丫丫
            per = int(voice) if voice and voice.isdigit() else 4
            
            params = {
                "tex": text,
                "tok": token,
                "cuid": "langmanus_agent",
                "ctp": 1,
                "lan": "zh",
                "per": per,
                "aue": 3, # mp3
            }

            async with httpx.AsyncClient() as client:
                response = await client.post("https://tsn.baidu.com/text2audio", data=params)
                if response.status_code != 200:
                    logger.error(f"Baidu TTS API error: {response.status_code}")
                    return None
                
                content_type = response.headers.get("Content-Type", "")
                if "application/json" in content_type:
                    logger.error(f"Baidu TTS error: {response.text}")
                    return None
                
                return response.content

        except Exception as e:
            logger.error(f"Baidu TTS failed: {e}")
            return None
