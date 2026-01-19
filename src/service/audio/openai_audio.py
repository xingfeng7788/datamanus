import logging
import io
from typing import Optional
from openai import AsyncOpenAI
from src.service.audio.base import ASRProvider, TTSProvider
from src.config.env import BASIC_API_KEY, BASIC_BASE_URL

logger = logging.getLogger(__name__)

# Using BASIC_API_KEY as default if specific ones aren't set in env
API_KEY = BASIC_API_KEY
BASE_URL = BASIC_BASE_URL

class OpenAIASR(ASRProvider):
    def __init__(self, api_key: str = API_KEY, base_url: str = BASE_URL):
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        try:
            # OpenAI expects a file-like object with a name for format detection
            audio_file = io.BytesIO(audio_data)
            audio_file.name = f"audio.{format}"
            
            response = await self.client.audio.transcriptions.create(
                model="whisper-1", 
                file=audio_file
            )
            return response.text
        except Exception as e:
            logger.error(f"OpenAI ASR failed: {e}")
            return None

class OpenAITTS(TTSProvider):
    def __init__(self, api_key: str = API_KEY, base_url: str = BASE_URL):
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)

    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        try:
            voice = voice or "alloy"
            response = await self.client.audio.speech.create(
                model="tts-1",
                voice=voice,
                input=text
            )
            return await response.read()
        except Exception as e:
            logger.error(f"OpenAI TTS failed: {e}")
            return None
