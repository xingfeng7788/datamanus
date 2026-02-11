"""
图像服务工厂
根据配置创建对应的图像服务提供者
"""

import logging
from typing import Dict, Optional, Type

from src.service.image.base import ImageProvider
from src.service.image.openai_image import OpenAIImageProvider
from src.service.image.volcengine import VolcengineImageProvider
from src.service.model_factory import model_factory

logger = logging.getLogger(__name__)

# 火山引擎 Seedream 支持的 provider_type 标识
VOLCENGINE_PROVIDER_TYPES = ["volcengine", "volc", "seedream", "ark"]


class ImageFactory:
    """图像服务工厂"""
    
    _providers: Dict[str, Type[ImageProvider]] = {
        "openai": OpenAIImageProvider,
        "dashscope": OpenAIImageProvider,  # DashScope 使用 OpenAI 兼容接口
        "volcengine": VolcengineImageProvider,
        "volc": VolcengineImageProvider,
        "seedream": VolcengineImageProvider,
        "ark": VolcengineImageProvider,
    }
    
    @classmethod
    def _detect_provider_type(cls, config: dict) -> str:
        """检测提供商类型"""
        provider_type = config.get("provider_type", "").lower()
        model_name = config.get("model", "").lower()
        
        # 通过 provider_type 判断
        if any(vt in provider_type for vt in VOLCENGINE_PROVIDER_TYPES):
            return "volcengine"
        
        # 通过模型名称判断（seedream 系列模型）
        if "seedream" in model_name or "seededit" in model_name:
            return "volcengine"
        
        # 默认使用 OpenAI 兼容接口
        return provider_type if provider_type in cls._providers else "openai"
    
    @classmethod
    def get_image_gen_provider(cls, config: Optional[dict] = None) -> Optional[ImageProvider]:
        """
        获取图像生成服务提供者
        
        Args:
            config: 可选的配置字典，如果不提供则从数据库获取
        """
        if config is None:
            config = model_factory.get_image_gen_config()
        
        if not config.get("model"):
            logger.warning("No image generation model configured")
            return None
        
        provider_type = cls._detect_provider_type(config)
        provider_cls = cls._providers.get(provider_type, OpenAIImageProvider)
        
        logger.info(f"Creating image gen provider: {provider_cls.__name__} for model: {config.get('model')}")
        return provider_cls(config)
    
    @classmethod
    def get_image_edit_provider(cls, config: Optional[dict] = None) -> Optional[ImageProvider]:
        """
        获取图像编辑服务提供者
        
        Args:
            config: 可选的配置字典，如果不提供则从数据库获取
        """
        if config is None:
            config = model_factory.get_image_edit_config()
        
        if not config.get("model"):
            logger.warning("No image edit model configured")
            return None
        
        provider_type = cls._detect_provider_type(config)
        provider_cls = cls._providers.get(provider_type, OpenAIImageProvider)
        
        logger.info(f"Creating image edit provider: {provider_cls.__name__} for model: {config.get('model')}")
        return provider_cls(config)
    
    @classmethod
    def supports_multi_image_fusion(cls, config: Optional[dict] = None) -> bool:
        """检查是否支持多图融合功能"""
        if config is None:
            config = model_factory.get_image_gen_config()
        provider_type = cls._detect_provider_type(config)
        return provider_type == "volcengine"
    
    @classmethod
    def supports_image_series(cls, config: Optional[dict] = None) -> bool:
        """检查是否支持组图生成功能"""
        if config is None:
            config = model_factory.get_image_gen_config()
        provider_type = cls._detect_provider_type(config)
        return provider_type == "volcengine"
