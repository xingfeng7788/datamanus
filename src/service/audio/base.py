import logging
from abc import ABC, abstractmethod
from typing import Optional

logger = logging.getLogger(__name__)

class ASRProvider(ABC):
    @abstractmethod
    async def speech_to_text(self, audio_data: bytes, format: str = "mp3", sample_rate: int = 16000) -> Optional[str]:
        """
        Converts speech to text.
        """
        pass

class TTSProvider(ABC):
    @abstractmethod
    async def text_to_speech(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        """
        Converts text to speech.
        """
        pass
