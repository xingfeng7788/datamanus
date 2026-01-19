import os
import logging
import re
import tempfile
import json
import httpx
from http import HTTPStatus
from typing import Optional
import dashscope
from dashscope.audio.tts_v2 import SpeechSynthesizer
from dashscope.audio.asr import Transcription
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

        # If it's short audio, we could use Recognition for faster results
        # But paraformer-v2 is usually used with Transcription
        
        with tempfile.NamedTemporaryFile(suffix=f".{format}", delete=False) as temp_file:
            temp_file.write(audio_data)
            temp_path = temp_file.name

        try:
            # Use Transcription for paraformer-v2
            task_response = Transcription.async_call(
                model=ASR_MODEL,
                file_urls=[f"file://{temp_path}"]
            )
            
            transcribe_response = Transcription.wait(task=task_response.output.task_id)
            
            if transcribe_response.status_code == HTTPStatus.OK:
                results = transcribe_response.output.get('results', [])
                if not results:
                    return None
                
                transcription = results[0]
                
                # Try multiple ways to get the text
                if 'transcription' in transcription:
                    content = transcription['transcription']
                    if isinstance(content, list):
                        return "".join([s.get('text', '') for s in content])
                    return str(content)
                
                if 'sentences' in transcription:
                    return "".join([s.get('text', '') for s in transcription['sentences']])
                
                if 'transcription_url' in transcription:
                    url = transcription['transcription_url']
                    async with httpx.AsyncClient() as client:
                        resp = await client.get(url)
                        if resp.status_code == 200:
                            data = resp.json()
                            if 'transcription' in data:
                                content = data['transcription']
                                if isinstance(content, list):
                                    return "".join([s.get('text', '') for s in content])
                                return str(content)
                            if 'sentences' in data:
                                return "".join([s.get('text', '') for s in data['sentences']])
            else:
                logger.error(f"DashScope ASR failed: {transcribe_response.message}")
            return None
        except Exception as e:
            logger.error(f"DashScope ASR exception: {e}")
            return None
        finally:
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except:
                    pass

class DashScopeTTS(TTSProvider):
    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        if not DASHSCOPE_API_KEY:
            logger.error("DASHSCOPE_API_KEY not set")
            return None
        
        # Default voices: longxiaochun, longlaotie, longshuo, longmiao, longyue, etc.
        voice = voice or "longxiaochun"
        clean_text = text.strip()
        # Filter out text with no alphanumeric or CJK characters
        if not clean_text or not re.search(r'[\w\u4e00-\u9fff]', clean_text):
            return None

        try:
            # CosyVoice is usually the TTS_MODEL
            synthesizer = SpeechSynthesizer(model=TTS_MODEL, voice=voice)
            audio = synthesizer.call(clean_text)
            if audio is None:
                logger.error("DashScope TTS returned None audio")
            return audio
        except Exception as e:
            logger.error(f"DashScope TTS failed: {e}")
            return None
