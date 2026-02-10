"""
音频服务基类
"""

import logging
from abc import ABC, abstractmethod
from typing import Optional

logger = logging.getLogger(__name__)


class ASRProvider(ABC):
    """语音识别提供者基类"""
    
    @abstractmethod
    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        """将语音转换为文本"""
        pass


class TTSProvider(ABC):
    """语音合成提供者基类"""
    
    @abstractmethod
    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        """将文本转换为语音"""
        pass
