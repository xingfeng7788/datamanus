"""
视频服务基类
定义视频生成操作的抽象接口
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List

logger = logging.getLogger(__name__)


@dataclass
class VideoGenerationResult:
    """视频生成结果"""
    success: bool
    video_path: Optional[str] = None
    video_url: Optional[str] = None
    task_id: Optional[str] = None
    error: Optional[str] = None
    duration: Optional[int] = None
    resolution: Optional[str] = None
    
    @property
    def message(self) -> str:
        if not self.success:
            return f"Error: {self.error}"
        if self.video_path:
            return f"Video successfully generated and saved to {self.video_path}"
        if self.video_url:
            return f"Video successfully generated: {self.video_url}"
        return "Video generation completed but no output available"


class VideoProvider(ABC):
    """视频服务提供者基类"""
    
    def __init__(self, config: dict):
        """
        初始化视频提供者
        
        Args:
            config: 包含 model, base_url, api_key, provider_type, extra_params 等配置
        """
        self.config = config
        self.model = config.get("model", "")
        self.base_url = config.get("base_url", "")
        self.api_key = config.get("api_key", "")
        self.extra_params = config.get("extra_params", {})
    
    @abstractmethod
    def text_to_video(
        self,
        prompt: str,
        filename: str,
        duration: int = 5,
        resolution: str = "720P",
        ratio: str = "16:9",
    ) -> VideoGenerationResult:
        """
        文生视频：根据文本描述生成视频
        
        Args:
            prompt: 视频描述文本
            filename: 保存的文件名
            duration: 视频时长（秒）
            resolution: 分辨率
            ratio: 宽高比
        """
        pass
    
    @abstractmethod
    def image_to_video(
        self,
        prompt: str,
        filename: str,
        first_frame_path: Optional[str] = None,
        last_frame_path: Optional[str] = None,
        duration: int = 5,
        resolution: str = "720P",
        ratio: str = "adaptive",
    ) -> VideoGenerationResult:
        """
        图生视频：基于首帧/尾帧图片生成视频
        
        Args:
            prompt: 视频描述文本
            filename: 保存的文件名
            first_frame_path: 首帧图片路径
            last_frame_path: 尾帧图片路径（可选）
            duration: 视频时长（秒）
            resolution: 分辨率
            ratio: 宽高比
        """
        pass
    
    @abstractmethod
    def reference_to_video(
        self,
        prompt: str,
        filename: str,
        reference_paths: List[str],
        duration: int = 5,
        resolution: str = "720P",
        ratio: str = "16:9",
    ) -> VideoGenerationResult:
        """
        参考生视频：基于参考图片/视频生成视频
        
        Args:
            prompt: 视频描述文本
            filename: 保存的文件名
            reference_paths: 参考图片/视频路径列表
            duration: 视频时长（秒）
            resolution: 分辨率
            ratio: 宽高比
        """
        pass
