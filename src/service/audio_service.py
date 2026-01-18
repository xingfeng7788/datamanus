import os
import logging
import base64
import io
import asyncio
import re
from typing import Optional
import dashscope
from dashscope.audio.tts_v2 import SpeechSynthesizer
from dashscope.audio.asr import Recognition
from src.config.env import DASHSCOPE_API_KEY, TTS_MODEL, ASR_MODEL

logger = logging.getLogger(__name__)

if DASHSCOPE_API_KEY:
    dashscope.api_key = DASHSCOPE_API_KEY

async def text_to_speech(text: str, voice: str = "longxiaochun") -> Optional[bytes]:
    """
    Converts text to speech using DashScope.
    """
    if not DASHSCOPE_API_KEY:
        logger.error("DASHSCOPE_API_KEY not set")
        return None
    
    # Remove whitespace and check if text is valid for synthesis
    clean_text = text.strip()
    # If text is empty or contains only non-alphanumeric/non-cjk characters, skip it
    if not clean_text or not re.search(r'[\w\u4e00-\u9fff]', clean_text):
        logger.warning(f"Skipping TTS for invalid/empty text: '{text}'")
        return None

    try:
        logger.info(f"Synthesizing text: '{clean_text[:50]}...'")
        # CosyVoice v2 API
        synthesizer = SpeechSynthesizer(model=TTS_MODEL, voice=voice)
        audio = synthesizer.call(clean_text)
        return audio
    except Exception as e:
        logger.error(f"TTS failed for text '{clean_text}': {e}")
        return None

async def speech_to_text(audio_data: bytes, format: str = "mp3") -> Optional[str]:
    """
    Converts speech to text using DashScope.
    """
    if not DASHSCOPE_API_KEY:
        logger.error("DASHSCOPE_API_KEY not set")
        return None

    try:
        recognition = Recognition(model=ASR_MODEL,
                                 format=format,
                                 sample_rate=16000)
        # Recognition is synchronous in the SDK for simple calls, 
        # but let's run it in an executor if needed.
        # For now, using it directly.
        result = recognition.call(audio_data)
        if result.status_code == 200:
            # Paraformer returns a list of sentences
            sentences = result.get_sentence()
            if sentences:
                return "".join([s['text'] for s in sentences])
        else:
            logger.error(f"ASR failed with code {result.status_code}: {result.message}")
        return None
    except Exception as e:
        logger.error(f"ASR failed: {e}")
        return None
