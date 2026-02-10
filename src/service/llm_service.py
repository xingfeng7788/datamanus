"""
LLM服务模块
提供统一的LLM客户端获取接口，优先从数据库获取配置
"""

from typing import Optional
from openai import OpenAI, AsyncOpenAI
from src.service.model_factory import model_factory
from src.models.model_config import ModelType


def get_llm_client(model_type: str = ModelType.LLM) -> OpenAI:
    """
    获取同步OpenAI客户端
    优先从数据库获取配置，如果没有则回退到环境变量
    
    Args:
        model_type: 模型类型，如 llm, reasoning, vl 等
    
    Returns:
        OpenAI: 同步客户端实例
    """
    config = model_factory.get_llm_config(model_type)
    return OpenAI(
        api_key=config["api_key"],
        base_url=config["base_url"],
    )


def get_async_llm_client(model_type: str = ModelType.LLM) -> AsyncOpenAI:
    """
    获取异步OpenAI客户端
    优先从数据库获取配置，如果没有则回退到环境变量
    
    Args:
        model_type: 模型类型，如 llm, reasoning, vl 等
    
    Returns:
        AsyncOpenAI: 异步客户端实例
    """
    config = model_factory.get_llm_config(model_type)
    return AsyncOpenAI(
        api_key=config["api_key"],
        base_url=config["base_url"],
    )


def get_vl_client() -> OpenAI:
    """获取视觉语言模型客户端"""
    return get_llm_client(ModelType.VL)


def get_reasoning_client() -> OpenAI:
    """获取推理模型客户端"""
    return get_llm_client(ModelType.REASONING)


def get_embedding_client() -> OpenAI:
    """获取嵌入模型客户端"""
    config = model_factory.get_embedding_config()
    return OpenAI(
        api_key=config["api_key"],
        base_url=config["base_url"],
    )


def get_image_gen_config() -> dict:
    """获取图像生成模型配置"""
    return model_factory.get_image_gen_config()


def get_image_edit_config() -> dict:
    """获取图像编辑模型配置"""
    return model_factory.get_image_edit_config()


def get_tts_config() -> dict:
    """获取TTS配置"""
    return model_factory.get_tts_config()


def get_asr_config() -> dict:
    """获取ASR配置"""
    return model_factory.get_asr_config()


# 便捷函数：获取当前激活的模型名称
def get_active_model_name(model_type: str) -> Optional[str]:
    """获取指定类型当前激活的模型名称"""
    config = model_factory.get_llm_config(model_type)
    return config.get("model")
