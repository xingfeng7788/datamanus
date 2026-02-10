"""
音频服务工厂
从环境变量获取配置
"""

import os
import logging
from typing import Dict, Optional, Type
from src.service.audio.base import ASRProvider, TTSProvider
from src.service.audio.dashscope import DashScopeASR, DashScopeTTS
from src.service.audio.openai_audio import OpenAIASR, OpenAITTS
from src.service.audio.edge import EdgeTTS
from src.service.audio.volcengine import VolcengineASR, VolcengineTTS
from src.service.audio.tencent import TencentASR, TencentTTS
from src.service.audio.baidu import BaiduASR, BaiduTTS
from src.service.audio.xunfei import XunfeiASR, XunfeiTTS
from src.service.audio.funasr import FunASRProvider

logger = logging.getLogger(__name__)


class AudioFactory:
    """音频服务工厂"""
    
    _asr_providers: Dict[str, Type[ASRProvider]] = {
        "dashscope": DashScopeASR,
        "openai": OpenAIASR,
        "volcengine": VolcengineASR,
        "tencent": TencentASR,
        "baidu": BaiduASR,
        "xunfei": XunfeiASR,
        "funasr": FunASRProvider,
    }
    
    _tts_providers: Dict[str, Type[TTSProvider]] = {
        "dashscope": DashScopeTTS,
        "openai": OpenAITTS,
        "edge": EdgeTTS,
        "volcengine": VolcengineTTS,
        "tencent": TencentTTS,
        "baidu": BaiduTTS,
        "xunfei": XunfeiTTS,
    }

    @classmethod
    def get_asr_provider(cls, engine: Optional[str] = None) -> Optional[ASRProvider]:
        """获取ASR提供者"""
        engine = engine or os.getenv("ASR_ENGINE", "volcengine")
        provider_cls = cls._asr_providers.get(engine.lower())
        if provider_cls:
            return provider_cls()
        logger.error(f"ASR engine {engine} not found")
        return None

    @classmethod
    def get_tts_provider(cls, engine: Optional[str] = None) -> Optional[TTSProvider]:
        """获取TTS提供者"""
        engine = engine or os.getenv("TTS_ENGINE", "volcengine")
        provider_cls = cls._tts_providers.get(engine.lower())
        if provider_cls:
            return provider_cls()
        logger.error(f"TTS engine {engine} not found")
        return None
