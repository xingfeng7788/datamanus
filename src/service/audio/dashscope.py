import os
import logging
import re
import tempfile
from typing import Optional
import dashscope
from dashscope.audio.tts_v2 import SpeechSynthesizer
from dashscope.audio.asr import Recognition, RecognitionCallback
from src.service.audio.base import ASRProvider, TTSProvider
from src.config.env import DASHSCOPE_API_KEY, TTS_MODEL, ASR_MODEL

logger = logging.getLogger(__name__)

if DASHSCOPE_API_KEY:
    dashscope.api_key = DASHSCOPE_API_KEY

class DashScopeASR(ASRProvider):
    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        if not DASHSCOPE_API_KEY:
            logger.error("DASHSCOPE_API_KEY not set")
            return None

        class SimpleCallback(RecognitionCallback):
            def on_open(self) -> None: pass
            def on_close(self) -> None: pass
            def on_event(self, result) -> None: pass
            def on_error(self, result) -> None: pass
            def on_complete(self) -> None: pass

        with tempfile.NamedTemporaryFile(suffix=f".{format}", delete=False) as temp_file:
            temp_file.write(audio_data)
            temp_path = temp_file.name

        try:
            callback = SimpleCallback()
            recognition = Recognition(model=ASR_MODEL,
                                     callback=callback,
                                     format=format,
                                     sample_rate=sample_rate)
            
            result = recognition.call(temp_path)
            
            if result.status_code == 200:
                sentences = result.get_sentence()
                if sentences:
                    return "".join([s['text'] for s in sentences])
            else:
                logger.error(f"DashScope ASR failed: {result.message}")
            return None
        except Exception as e:
            logger.error(f"DashScope ASR exception: {e}")
            return None
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

class DashScopeTTS(TTSProvider):
    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        if not DASHSCOPE_API_KEY:
            logger.error("DASHSCOPE_API_KEY not set")
            return None
        
        voice = voice or "longxiaochun"
        clean_text = text.strip()
        if not clean_text or not re.search(r'[\w\u4e00-\u9fff]', clean_text):
            return None

        try:
            synthesizer = SpeechSynthesizer(model=TTS_MODEL, voice=voice)
            audio = synthesizer.call(clean_text)
            return audio
        except Exception as e:
            logger.error(f"DashScope TTS failed: {e}")
            return None
