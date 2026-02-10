import logging
import io
from typing import Optional
from openai import AsyncOpenAI
from src.service.audio.base import ASRProvider, TTSProvider
from src.service.model_factory import model_factory
from src.models.model_config import ModelType

logger = logging.getLogger(__name__)


class OpenAIASR(ASRProvider):
    def __init__(self, api_key: str = None, base_url: str = None):
        # 如果没有传入参数，从model_factory获取LLM配置
        if api_key is None or base_url is None:
            config = model_factory.get_llm_config(ModelType.LLM)
            api_key = api_key or config.get("api_key")
            base_url = base_url or config.get("base_url")
        
        self.client = AsyncOpenAI(
            api_key=api_key, 
            base_url=base_url
        )

    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        try:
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
    def __init__(self, api_key: str = None, base_url: str = None):
        # 如果没有传入参数，从model_factory获取LLM配置
        if api_key is None or base_url is None:
            config = model_factory.get_llm_config(ModelType.LLM)
            api_key = api_key or config.get("api_key")
            base_url = base_url or config.get("base_url")
        
        self.client = AsyncOpenAI(
            api_key=api_key, 
            base_url=base_url
        )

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
