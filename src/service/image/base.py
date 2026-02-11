"""
图像服务基类
定义图像生成、编辑等操作的抽象接口
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List, Union

logger = logging.getLogger(__name__)


@dataclass
class ImageGenerationResult:
    """图像生成结果"""
    success: bool
    saved_files: List[str] = field(default_factory=list)
    error: Optional[str] = None
    
    @property
    def message(self) -> str:
        if not self.success:
            return f"Error: {self.error}"
        if len(self.saved_files) == 0:
            return "Error: No images were generated"
        elif len(self.saved_files) == 1:
            return f"Image successfully generated and saved to {self.saved_files[0]}"
        else:
            files_list = ", ".join(self.saved_files)
            return f"Successfully generated {len(self.saved_files)} images and saved to: {files_list}"


class ImageProvider(ABC):
    """图像服务提供者基类"""
    
    def __init__(self, config: dict):
        """
        初始化图像提供者
        
        Args:
            config: 包含 model, base_url, api_key, provider_type, extra_params 等配置
        """
        self.config = config
        self.model = config.get("model", "")
        self.base_url = config.get("base_url", "")
        self.api_key = config.get("api_key", "")
        self.extra_params = config.get("extra_params", {})
    
    @abstractmethod
    def text_to_image(
        self,
        prompt: str,
        filename: str,
        image_count: int = 1,
        size: Optional[str] = None,
    ) -> ImageGenerationResult:
        """
        文生图：根据文本描述生成图像
        
        Args:
            prompt: 图像描述文本
            filename: 保存的文件名
            image_count: 生成图片数量（1-4）
            size: 图片尺寸
        """
        pass
    
    @abstractmethod
    def image_to_image(
        self,
        image_path: str,
        prompt: str,
        filename: str,
        size: Optional[str] = None,
    ) -> ImageGenerationResult:
        """
        图生图：基于参考图和文本描述生成新图像
        
        Args:
            image_path: 参考图片路径
            prompt: 编辑描述文本
            filename: 保存的文件名
            size: 图片尺寸
        """
        pass
    
    def multi_image_fusion(
        self,
        image_paths: List[str],
        prompt: str,
        filename: str,
        size: Optional[str] = None,
    ) -> ImageGenerationResult:
        """
        多图融合：融合多张参考图的特征生成新图像
        仅部分提供商支持（如火山引擎 Seedream）
        
        Args:
            image_paths: 参考图片路径列表
            prompt: 融合描述文本
            filename: 保存的文件名
            size: 图片尺寸
        """
        return ImageGenerationResult(
            success=False,
            error="Multi-image fusion is not supported by this provider"
        )
    
    def generate_image_series(
        self,
        prompt: str,
        filename: str,
        image_count: int = 4,
        reference_images: Optional[List[str]] = None,
        size: Optional[str] = None,
    ) -> ImageGenerationResult:
        """
        组图生成：生成一组内容关联的图像
        仅部分提供商支持（如火山引擎 Seedream）
        
        Args:
            prompt: 组图描述文本
            filename: 保存的文件名基础名
            image_count: 生成图片数量（1-4）
            reference_images: 可选的参考图片路径列表
            size: 图片尺寸
        """
        return ImageGenerationResult(
            success=False,
            error="Image series generation is not supported by this provider"
        )
