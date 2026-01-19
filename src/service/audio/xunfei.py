import base64
import hashlib
import hmac
import json
import logging
import time
from typing import Optional
import httpx
from src.service.audio.base import ASRProvider, TTSProvider
from src.config.env import XUNFEI_APP_ID, XUNFEI_API_KEY, XUNFEI_API_SECRET

logger = logging.getLogger(__name__)

class XunfeiASR(ASRProvider):
    # Xunfei Lfasr (Large File ASR) or IAT (iFlytek Active Transcription)
    # Here we use IAT WebAPI: https://www.xfyun.cn/doc/asr/voicedictation/API.html
    # Note: IAT usually uses WebSockets. For REST, we might need to use another one or stick to WebSockets.
    # Let's use the WebSocket implementation for one-off as it's common for Xunfei.
    
    def __init__(self):
        self.app_id = XUNFEI_APP_ID
        self.api_key = XUNFEI_API_KEY
        self.api_secret = XUNFEI_API_SECRET

    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        if not self.app_id or not self.api_key or not self.api_secret:
            logger.error("Xunfei ASR credentials missing")
            return None

        # Implementation simplified to send all data over WebSocket
        import websockets
        from datetime import datetime
        from wsgiref.handlers import format_date_time
        from time import mktime
        from urllib.parse import urlencode

        date = format_date_time(mktime(datetime.now().timetuple()))
        signature_origin = f"host: iat-api.xfyun.cn\ndate: {date}\nGET /v2/iat HTTP/1.1"
        signature_sha = hmac.new(self.api_secret.encode('utf-8'), signature_origin.encode('utf-8'), digestmod=hashlib.sha256).digest()
        signature_sha = base64.b64encode(signature_sha).decode(encoding='utf-8')
        authorization_origin = f'api_key="{self.api_key}", algorithm="hmac-sha256", headers="host date request-line", signature="{signature_sha}"'
        authorization = base64.b64encode(authorization_origin.encode('utf-8')).decode(encoding='utf-8')
        
        v = {
            "authorization": authorization,
            "date": date,
            "host": "iat-api.xfyun.cn"
        }
        url = "wss://iat-api.xfyun.cn/v2/iat?" + urlencode(v)

        try:
            async with websockets.connect(url) as ws:
                # 1. Send first frame
                data = {
                    "common": {"app_id": self.app_id},
                    "business": {
                        "domain": "iat",
                        "language": "zh_cn",
                        "accent": "mandarin",
                        "vinfo": 1,
                        "vad_eos": 10000
                    },
                    "data": {
                        "status": 0,
                        "format": "audio/L16;rate=16000" if format == "pcm" else f"audio/{format}",
                        "encoding": "raw" if format == "pcm" else format,
                        "audio": base64.b64encode(audio_data[:1280]).decode('utf-8')
                    }
                }
                await ws.send(json.dumps(data))
                
                # 2. Send remaining data
                # Send in chunks of 1280 bytes
                chunk_size = 1280
                for i in range(1280, len(audio_data), chunk_size):
                    status = 1
                    if i + chunk_size >= len(audio_data):
                        status = 2
                    
                    chunk = audio_data[i:i+chunk_size]
                    data = {
                        "data": {
                            "status": status,
                            "format": "audio/L16;rate=16000" if format == "pcm" else f"audio/{format}",
                            "encoding": "raw" if format == "pcm" else format,
                            "audio": base64.b64encode(chunk).decode('utf-8')
                        }
                    }
                    await ws.send(json.dumps(data))
                
                # 3. Receive results
                result_text = ""
                async for message in ws:
                    msg = json.loads(message)
                    if msg["code"] != 0:
                        logger.error(f"Xunfei ASR error: {msg['message']}")
                        break
                    
                    # Parse text from ws
                    data = msg.get("data", {})
                    result = data.get("result", {})
                    if result:
                        ws_list = result.get("ws", [])
                        for w in ws_list:
                            cw = w.get("cw", [])
                            for c in cw:
                                result_text += c.get("w", "")
                    
                    if data.get("status") == 2:
                        break
                return result_text

        except Exception as e:
            logger.error(f"Xunfei ASR failed: {e}")
            return None

class XunfeiTTS(TTSProvider):
    # Xunfei TTS WebAPI: https://www.xfyun.cn/doc/tts/online_tts/API.html
    
    def __init__(self):
        self.app_id = XUNFEI_APP_ID
        self.api_key = XUNFEI_API_KEY
        self.api_secret = XUNFEI_API_SECRET

    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        if not self.app_id or not self.api_key or not self.api_secret:
            logger.error("Xunfei TTS credentials missing")
            return None

        import websockets
        from datetime import datetime
        from wsgiref.handlers import format_date_time
        from time import mktime
        from urllib.parse import urlencode

        date = format_date_time(mktime(datetime.now().timetuple()))
        signature_origin = f"host: tts-api.xfyun.cn\ndate: {date}\nGET /v2/tts HTTP/1.1"
        signature_sha = hmac.new(self.api_secret.encode('utf-8'), signature_origin.encode('utf-8'), digestmod=hashlib.sha256).digest()
        signature_sha = base64.b64encode(signature_sha).decode(encoding='utf-8')
        authorization_origin = f'api_key="{self.api_key}", algorithm="hmac-sha256", headers="host date request-line", signature="{signature_sha}"'
        authorization = base64.b64encode(authorization_origin.encode('utf-8')).decode(encoding='utf-8')
        
        v = {
            "authorization": authorization,
            "date": date,
            "host": "tts-api.xfyun.cn"
        }
        url = "wss://tts-api.xfyun.cn/v2/tts?" + urlencode(v)

        try:
            async with websockets.connect(url) as ws:
                data = {
                    "common": {"app_id": self.app_id},
                    "business": {
                        "aue": "lame",
                        "sfl": 1,
                        "tte": "UTF8",
                        "vcn": voice or "xiaoyan",
                        "pitch": 50,
                        "speed": 50
                    },
                    "data": {
                        "status": 2,
                        "text": base64.b64encode(text.encode('utf-8')).decode('utf-8')
                    }
                }
                await ws.send(json.dumps(data))
                
                audio_data = b""
                async for message in ws:
                    msg = json.loads(message)
                    if msg["code"] != 0:
                        logger.error(f"Xunfei TTS error: {msg['message']}")
                        break
                    
                    data = msg.get("data", {})
                    audio = data.get("audio")
                    if audio:
                        audio_data += base64.b64decode(audio)
                    
                    if data.get("status") == 2:
                        break
                return audio_data

        except Exception as e:
            logger.error(f"Xunfei TTS failed: {e}")
            return None
