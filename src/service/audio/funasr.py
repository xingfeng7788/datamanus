import json
import logging
import asyncio
from typing import Optional
from src.service.audio.base import ASRProvider
from src.config.env import FUNASR_MODE, FUNASR_SERVER_URL, FUNASR_MODEL_DIR

logger = logging.getLogger(__name__)

class FunASRProvider(ASRProvider):
    def __init__(self):
        self.mode = FUNASR_MODE
        self.server_url = FUNASR_SERVER_URL
        self.model_dir = FUNASR_MODEL_DIR
        self._local_model = None

    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        if self.mode == "local":
            return await self._speech_to_text_local(audio_data, format, sample_rate)
        else:
            return await self._speech_to_text_server(audio_data, format, sample_rate)

    async def _speech_to_text_server(self, audio_data: bytes, format: str, sample_rate: int) -> Optional[str]:
        import websockets
        try:
            async with websockets.connect(self.server_url) as ws:
                # 1. Send config
                config = {
                    "mode": "offline",
                    "chunk_size": [5, 10, 5],
                    "chunk_interval": 10,
                    "wav_name": "langmanus",
                    "is_speaking": True,
                    "itn": True,
                }
                await ws.send(json.dumps(config))
                
                # 2. Send audio data
                await ws.send(audio_data)
                
                # 3. Send end of speech
                await ws.send(json.dumps({"is_speaking": False}))
                
                # 4. Receive response
                result_text = ""
                async for message in ws:
                    msg = json.loads(message)
                    result_text += msg.get("text", "")
                    if msg.get("is_final"):
                        break
                return result_text
        except Exception as e:
            logger.error(f"FunASR server failed: {e}")
            return None

    async def _speech_to_text_local(self, audio_data: bytes, format: str, sample_rate: int) -> Optional[str]:
        try:
            from funasr import AutoModel
            if self._local_model is None:
                self._local_model = AutoModel(
                    model=self.model_dir,
                    disable_update=True,
                )
            
            # funasr.generate is blocking, run in thread
            result = await asyncio.to_thread(
                self._local_model.generate,
                input=audio_data,
                cache={},
                language="auto",
                use_itn=True,
            )
            if result and len(result) > 0:
                return result[0].get("text", "")
            return None
        except ImportError:
            logger.error("funasr package not installed for local mode")
            return None
        except Exception as e:
            logger.error(f"FunASR local failed: {e}")
            return None
