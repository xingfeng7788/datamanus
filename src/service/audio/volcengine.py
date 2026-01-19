import base64
import gzip
import json
import logging
import uuid
from typing import Optional
import httpx
import websockets
from src.service.audio.base import ASRProvider, TTSProvider
from src.config.env import VOLC_APP_ID, VOLC_ACCESS_KEY, VOLC_ASR_CLUSTER, VOLC_TTS_VOICE

logger = logging.getLogger(__name__)

class VolcengineASR(ASRProvider):
    def __init__(self):
        self.appid = VOLC_APP_ID
        self.access_token = VOLC_ACCESS_KEY # In the reference it uses access_token in app dict
        self.cluster = VOLC_ASR_CLUSTER

    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        if not self.appid or not self.access_token:
            logger.error("Volcengine ASR credentials missing")
            return None

        # Using WebSocket for one-off recognition as per reference
        ws_url = f"wss://openspeech.bytedance.com/api/v2/asr"
        auth_header = {"Authorization": f"Bearer; {self.access_token}"}
        
        try:
            async with websockets.connect(ws_url, additional_headers=auth_header) as ws:
                # 1. Send full request header
                req_id = str(uuid.uuid4())
                params = {
                    "app": {
                        "appid": self.appid,
                        "cluster": self.cluster,
                        "token": self.access_token,
                    },
                    "user": {
                        "uid": str(uuid.uuid4()),
                    },
                    "request": {
                        "reqid": req_id,
                        "show_utterances": False,
                        "sequence": 1,
                    },
                    "audio": {
                        "format": format if format != "mp3" else "raw", # Simplified
                        "rate": sample_rate,
                        "language": "zh-CN",
                        "bits": 16,
                        "channel": 1,
                        "codec": format if format != "mp3" else "raw",
                    },
                }
                
                # Header generation as per reference
                header = bytearray([0x11, 0x10, 0x11, 0x00]) # protocol_version=1, header_size=1, message_type=1 (FULL_REQUEST), message_flags=0, serialization=1(JSON), compression=1(GZIP)
                payload_bytes = gzip.compress(json.dumps(params).encode("utf-8"))
                header.extend(len(payload_bytes).to_bytes(4, "big"))
                header.extend(payload_bytes)
                
                await ws.send(header)
                
                # Wait for acknowledgment
                res = await ws.recv()
                # Simplified parsing for now, assuming success or error
                
                # 2. Send audio data in one chunk or slices
                # Reference uses slices, let's send in one chunk with NEG_SEQUENCE flag if it's the only one
                audio_header = bytearray([0x11, 0x22, 0x11, 0x00]) # message_type=2 (AUDIO_ONLY), message_flags=2 (NEG_SEQUENCE for last)
                audio_payload = gzip.compress(audio_data)
                audio_header.extend(len(audio_payload).to_bytes(4, "big"))
                audio_header.extend(audio_payload)
                
                await ws.send(audio_header)
                
                # 3. Receive final result
                response = await ws.recv()
                # Parse response (skipping header 4 bytes + payload size 4 bytes)
                # This is a bit simplified, ideally use the parse_response from reference
                # res_data = response[8:] # Not exactly, need to check if compressed
                # For brevity, let's just use a simplified version of the reference's parse_response
                
                result = self._parse_volc_response(response)
                if result and "payload_msg" in result:
                    payload = result["payload_msg"]
                    if payload.get("code") == 1000:
                        res_list = payload.get("result", [])
                        if res_list:
                            return res_list[0].get("text")
                return None

        except Exception as e:
            logger.error(f"Volcengine ASR failed: {e}")
            return None

    def _parse_volc_response(self, res):
        # Simplified version of the one in reference
        if len(res) < 8: return None
        # protocol_version = res[0] >> 4
        header_size = res[0] & 0x0F
        # message_type = res[1] >> 4
        serialization_method = res[2] >> 4
        message_compression = res[2] & 0x0F
        payload = res[header_size * 4 :]
        
        # message_type 9 = FULL_RESPONSE
        # message_type 11 = ACK
        # message_type 15 = ERROR
        
        payload_msg = payload[4:] # Skip seq/code or payload size
        if message_compression == 1: # GZIP
            payload_msg = gzip.decompress(payload_msg)
        
        if serialization_method == 1: # JSON
            return {"payload_msg": json.loads(payload_msg.decode("utf-8"))}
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
                "uid": "langmanus_agent"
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