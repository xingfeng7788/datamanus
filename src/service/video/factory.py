"""
视频服务工厂
根据配置创建对应的视频服务提供者
"""

import logging
from typing import Dict, Optional, Type

from src.service.video.base import VideoProvider
from src.service.video.volcengine import VolcengineVideoProvider
from src.service.video.dashscope import DashscopeVideoProvider
from src.service.model_factory import model_factory

logger = logging.getLogger(__name__)

# 火山引擎 provider_type 标识
VOLCENGINE_PROVIDER_TYPES = ["volcengine", "volc", "seedance", "ark"]
# 阿里百炼 provider_type 标识
DASHSCOPE_PROVIDER_TYPES = ["dashscope", "aliyun", "wanxiang", "wan"]


class VideoFactory:
    """视频服务工厂"""
    
    _providers: Dict[str, Type[VideoProvider]] = {
        "volcengine": VolcengineVideoProvider,
        "volc": VolcengineVideoProvider,
        "seedance": VolcengineVideoProvider,
        "ark": VolcengineVideoProvider,
        "dashscope": DashscopeVideoProvider,
        "aliyun": DashscopeVideoProvider,
        "wanxiang": DashscopeVideoProvider,
        "wan": DashscopeVideoProvider,
    }
    
    @classmethod
    def _detect_provider_type(cls, config: dict) -> str:
        """检测提供商类型"""
        provider_type = config.get("provider_type", "").lower()
        model_name = config.get("model", "").lower()
        
        # 通过 provider_type 判断
        if any(vt in provider_type for vt in VOLCENGINE_PROVIDER_TYPES):
            return "volcengine"
        if any(dt in provider_type for dt in DASHSCOPE_PROVIDER_TYPES):
            return "dashscope"
        
        # 通过模型名称判断
        if "seedance" in model_name or "doubao" in model_name:
            return "volcengine"
        if "wan" in model_name:
            return "dashscope"
        
        # 默认使用火山引擎
        return provider_type if provider_type in cls._providers else "volcengine"
    
    @classmethod
    def get_t2v_provider(cls, config: Optional[dict] = None) -> Optional[VideoProvider]:
        """
        获取文生视频服务提供者
        
        Args:
            config: 可选的配置字典，如果不提供则从数据库获取
        """
        if config is None:
            config = model_factory.get_video_t2v_config()
        
        if not config.get("model"):
            logger.warning("No text-to-video model configured")
            return None
        
        provider_type = cls._detect_provider_type(config)
        provider_cls = cls._providers.get(provider_type, VolcengineVideoProvider)
        
        logger.info(f"Creating T2V provider: {provider_cls.__name__} for model: {config.get('model')}")
        return provider_cls(config)
    
    @classmethod
    def get_i2v_provider(cls, config: Optional[dict] = None) -> Optional[VideoProvider]:
        """
        获取图生视频服务提供者
        
        Args:
            config: 可选的配置字典，如果不提供则从数据库获取
        """
        if config is None:
            config = model_factory.get_video_i2v_config()
        
        if not config.get("model"):
            logger.warning("No image-to-video model configured")
            return None
        
        provider_type = cls._detect_provider_type(config)
        provider_cls = cls._providers.get(provider_type, VolcengineVideoProvider)
        
        logger.info(f"Creating I2V provider: {provider_cls.__name__} for model: {config.get('model')}")
        return provider_cls(config)
    
    @classmethod
    def get_r2v_provider(cls, config: Optional[dict] = None) -> Optional[VideoProvider]:
        """
        获取参考生视频服务提供者
        
        Args:
            config: 可选的配置字典，如果不提供则从数据库获取
        """
        if config is None:
            config = model_factory.get_video_r2v_config()
        
        if not config.get("model"):
            logger.warning("No reference-to-video model configured")
            return None
        
        provider_type = cls._detect_provider_type(config)
        provider_cls = cls._providers.get(provider_type, VolcengineVideoProvider)
        
        logger.info(f"Creating R2V provider: {provider_cls.__name__} for model: {config.get('model')}")
        return provider_cls(config)
