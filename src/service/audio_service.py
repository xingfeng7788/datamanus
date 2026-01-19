import logging
from typing import Optional
from src.service.audio.factory import AudioFactory

logger = logging.getLogger(__name__)

async def text_to_speech(text: str, voice: Optional[str] = None, engine: Optional[str] = None) -> Optional[bytes]:
    """
    Converts text to speech using the configured or specified engine.
    """
    provider = AudioFactory.get_tts_provider(engine)
    if not provider:
        return None
    
    return await provider.text_to_speech(text, voice)

async def speech_to_text(audio_data: bytes, format: str = "mp3", engine: Optional[str] = None) -> Optional[str]:
    """
    Converts speech to text using the configured or specified engine.
    """
    provider = AudioFactory.get_asr_provider(engine)
    if not provider:
        return None
    
    return await provider.speech_to_text(audio_data, format)