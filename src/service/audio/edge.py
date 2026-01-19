import logging
import asyncio
from typing import Optional
from src.service.audio.base import TTSProvider

logger = logging.getLogger(__name__)

class EdgeTTS(TTSProvider):
    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        try:
            import edge_tts
            # Default voice if not provided
            voice = voice or "zh-CN-XiaoxiaoNeural"
            communicate = edge_tts.Communicate(text, voice)
            audio_data = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data += chunk["data"]
            return audio_data
        except ImportError:
            logger.error("edge-tts package not installed")
            return None
        except Exception as e:
            logger.error(f"Edge TTS failed: {e}")
            return None
