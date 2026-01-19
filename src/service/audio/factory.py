import os
import logging
from typing import Dict, Optional, Type
from src.service.audio.base import ASRProvider, TTSProvider
from src.service.audio.dashscope import DashScopeASR, DashScopeTTS
from src.service.audio.openai_audio import OpenAIASR, OpenAITTS
from src.service.audio.edge import EdgeTTS
from src.service.audio.volcengine import VolcengineASR, VolcengineTTS

logger = logging.getLogger(__name__)

class AudioFactory:
    _asr_providers: Dict[str, Type[ASRProvider]] = {
        "dashscope": DashScopeASR,
        "openai": OpenAIASR,
        "volcengine": VolcengineASR,
    }
    
    _tts_providers: Dict[str, Type[TTSProvider]] = {
        "dashscope": DashScopeTTS,
        "openai": OpenAITTS,
        "edge": EdgeTTS,
        "volcengine": VolcengineTTS,
    }

    @classmethod
    def get_asr_provider(cls, engine: Optional[str] = None) -> Optional[ASRProvider]:
        engine = engine or os.getenv("ASR_ENGINE", "dashscope")
        provider_cls = cls._asr_providers.get(engine.lower())
        if provider_cls:
            return provider_cls()
        logger.error(f"ASR engine {engine} not found")
        return None

    @classmethod
    def get_tts_provider(cls, engine: Optional[str] = None) -> Optional[TTSProvider]:
        engine = engine or os.getenv("TTS_ENGINE", "dashscope")
        provider_cls = cls._tts_providers.get(engine.lower())
        if provider_cls:
            return provider_cls()
        logger.error(f"TTS engine {engine} not found")
        return None
