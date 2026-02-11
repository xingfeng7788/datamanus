"""
模型工厂模块
使用工厂模式从数据库获取模型配置并创建对应的客户端实例

NOTE: LLM模型配置现在完全从数据库获取，不再使用环境变量
如果数据库中没有配置，将返回空配置（需要在Admin Panel中配置模型）
"""

import os
import threading
from typing import Dict, Optional, Any, Tuple
from functools import lru_cache
from sqlalchemy.orm import Session
from openai import AsyncOpenAI, AsyncAzureOpenAI

from src.database import SessionLocal
from src.models.model_config import ModelConfig, ModelProvider, ModelType, ProviderType
# 语音相关配置仍从环境变量获取
from src.config.env import (
    ASR_ENGINE, TTS_ENGINE,
    DASHSCOPE_API_KEY, TTS_MODEL, ASR_MODEL,
    VOLC_APP_ID, VOLC_ACCESS_KEY, VOLC_SECRET_KEY, VOLC_ASR_CLUSTER, VOLC_TTS_VOICE,
)


class ModelFactory:
    """模型工厂类 - 单例模式"""
    _instance = None
    _lock = threading.Lock()
    _cache: Dict[str, Any] = {}
    _cache_timestamp: Dict[str, float] = {}
    _cache_ttl = 300  # 缓存5分钟

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, '_initialized'):
            self._initialized = True
            self._cache = {}

    def _get_db(self) -> Session:
        """获取数据库会话"""
        return SessionLocal()

    def clear_cache(self):
        """清除缓存"""
        self._cache.clear()
        self._cache_timestamp.clear()

    def _get_active_config(self, model_type: str, db: Session) -> Optional[Tuple[ModelConfig, ModelProvider]]:
        """获取指定类型的激活配置"""
        config = db.query(ModelConfig).filter(
            ModelConfig.model_type == model_type,
            ModelConfig.is_active == True
        ).first()
        
        if not config:
            return None
            
        provider = db.query(ModelProvider).filter(
            ModelProvider.id == config.provider_id
        ).first()
        
        if not provider:
            return None
            
        return (config, provider)

    def get_llm_config(self, model_type: str = ModelType.LLM) -> Dict[str, Any]:
        """
        获取LLM配置
        优先从数据库获取，如果没有则回退到环境变量
        """
        cache_key = f"llm_{model_type}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        db = self._get_db()
        try:
            result = self._get_active_config(model_type, db)
            
            if result:
                config, provider = result
                llm_config = {
                    "model": config.model_name,
                    "base_url": provider.base_url,
                    "api_key": provider.api_key,
                    "max_tokens": config.max_tokens or 4096,
                    "max_input_tokens": config.max_input_tokens,
                    "temperature": float(config.temperature or 0.7),
                    "api_type": provider.provider_type,
                    "api_version": provider.api_version or "",
                    "provider_name": provider.name,
                    "config_name": config.name,
                }
                self._cache[cache_key] = llm_config
                return llm_config
        finally:
            db.close()

        # 如果数据库中没有配置，返回空配置
        # 用户需要在Admin Panel中配置模型
        return {
            "model": "",
            "base_url": "",
            "api_key": "",
            "max_tokens": 4096,
            "temperature": 0.7,
            "api_type": "openai",
            "api_version": "",
        }

    def get_embedding_config(self) -> Dict[str, Any]:
        """获取嵌入模型配置"""
        cache_key = "embedding"
        if cache_key in self._cache:
            return self._cache[cache_key]

        db = self._get_db()
        try:
            result = self._get_active_config(ModelType.EMBEDDING, db)
            
            if result:
                config, provider = result
                embed_config = {
                    "model": config.model_name,
                    "base_url": provider.base_url,
                    "api_key": provider.api_key,
                    "dims": config.embedding_dims,
                    "provider_type": provider.provider_type,
                }
                self._cache[cache_key] = embed_config
                return embed_config
        finally:
            db.close()

        # 如果数据库中没有配置，返回空配置
        return {
            "model": "",
            "base_url": "",
            "api_key": "",
            "dims": 1536,
            "provider_type": "openai",
        }

    def get_rerank_config(self) -> Dict[str, Any]:
        """获取重排序模型配置"""
        cache_key = "rerank"
        if cache_key in self._cache:
            return self._cache[cache_key]

        db = self._get_db()
        try:
            result = self._get_active_config(ModelType.RERANK, db)
            
            if result:
                config, provider = result
                rerank_config = {
                    "model": config.model_name,
                    "base_url": provider.base_url,
                    "api_key": provider.api_key,
                    "provider_type": provider.provider_type,
                }
                self._cache[cache_key] = rerank_config
                return rerank_config
        finally:
            db.close()

        # 如果数据库中没有配置，返回空配置
        return {
            "model": "",
            "base_url": "",
            "api_key": "",
            "provider_type": "dashscope",
        }

    def get_tts_config(self) -> Dict[str, Any]:
        """获取TTS配置"""
        cache_key = "tts"
        if cache_key in self._cache:
            return self._cache[cache_key]

        db = self._get_db()
        try:
            result = self._get_active_config(ModelType.TTS, db)
            
            if result:
                config, provider = result
                tts_config = {
                    "model": config.model_name,
                    "voice_id": config.voice_id,
                    "api_key": provider.api_key,
                    "api_secret": provider.api_secret,
                    "base_url": provider.base_url,
                    "provider_type": provider.provider_type,
                    "extra_config": provider.extra_config or {},
                    "extra_params": config.extra_params or {},
                }
                self._cache[cache_key] = tts_config
                return tts_config
        finally:
            db.close()

        # 回退到环境变量
        return {
            "model": TTS_MODEL,
            "voice_id": VOLC_TTS_VOICE,
            "api_key": DASHSCOPE_API_KEY,
            "provider_type": TTS_ENGINE,
            "extra_config": {
                "volc_app_id": VOLC_APP_ID,
                "volc_access_key": VOLC_ACCESS_KEY,
            },
        }

    def get_asr_config(self) -> Dict[str, Any]:
        """获取ASR配置"""
        cache_key = "asr"
        if cache_key in self._cache:
            return self._cache[cache_key]

        db = self._get_db()
        try:
            result = self._get_active_config(ModelType.ASR, db)
            
            if result:
                config, provider = result
                asr_config = {
                    "model": config.model_name,
                    "cluster_id": config.cluster_id,
                    "api_key": provider.api_key,
                    "api_secret": provider.api_secret,
                    "base_url": provider.base_url,
                    "provider_type": provider.provider_type,
                    "extra_config": provider.extra_config or {},
                    "extra_params": config.extra_params or {},
                }
                self._cache[cache_key] = asr_config
                return asr_config
        finally:
            db.close()

        # 回退到环境变量
        return {
            "model": ASR_MODEL,
            "cluster_id": VOLC_ASR_CLUSTER,
            "api_key": DASHSCOPE_API_KEY,
            "provider_type": ASR_ENGINE,
            "extra_config": {
                "volc_app_id": VOLC_APP_ID,
                "volc_access_key": VOLC_ACCESS_KEY,
            },
        }

    def get_image_gen_config(self) -> Dict[str, Any]:
        """获取图像生成模型配置"""
        cache_key = "image_gen"
        if cache_key in self._cache:
            return self._cache[cache_key]

        db = self._get_db()
        try:
            result = self._get_active_config(ModelType.IMAGE_GEN, db)
            
            if result:
                config, provider = result
                img_config = {
                    "model": config.model_name,
                    "base_url": provider.base_url,
                    "api_key": provider.api_key,
                    "provider_type": provider.provider_type,
                    "extra_params": config.extra_params or {},
                }
                self._cache[cache_key] = img_config
                return img_config
        finally:
            db.close()

        # 如果数据库中没有配置，返回空配置
        return {
            "model": "",
            "base_url": "",
            "api_key": "",
            "provider_type": "dashscope",
        }

    def get_image_edit_config(self) -> Dict[str, Any]:
        """获取图像编辑模型配置"""
        cache_key = "image_edit"
        if cache_key in self._cache:
            return self._cache[cache_key]

        db = self._get_db()
        try:
            result = self._get_active_config(ModelType.IMAGE_EDIT, db)
            
            if result:
                config, provider = result
                img_config = {
                    "model": config.model_name,
                    "base_url": provider.base_url,
                    "api_key": provider.api_key,
                    "provider_type": provider.provider_type,
                    "extra_params": config.extra_params or {},
                }
                self._cache[cache_key] = img_config
                return img_config
        finally:
            db.close()

        # 如果数据库中没有配置，返回空配置
        return {
            "model": "",
            "base_url": "",
            "api_key": "",
            "provider_type": "dashscope",
        }

    def get_video_t2v_config(self) -> Dict[str, Any]:
        """获取文生视频模型配置"""
        cache_key = "video_t2v"
        if cache_key in self._cache:
            return self._cache[cache_key]

        db = self._get_db()
        try:
            result = self._get_active_config(ModelType.VIDEO_T2V, db)
            
            if result:
                config, provider = result
                video_config = {
                    "model": config.model_name,
                    "base_url": provider.base_url,
                    "api_key": provider.api_key,
                    "provider_type": provider.provider_type,
                    "extra_params": config.extra_params or {},
                }
                self._cache[cache_key] = video_config
                return video_config
        finally:
            db.close()

        return {
            "model": "",
            "base_url": "",
            "api_key": "",
            "provider_type": "volcengine",
        }

    def get_video_i2v_config(self) -> Dict[str, Any]:
        """获取图生视频模型配置"""
        cache_key = "video_i2v"
        if cache_key in self._cache:
            return self._cache[cache_key]

        db = self._get_db()
        try:
            result = self._get_active_config(ModelType.VIDEO_I2V, db)
            
            if result:
                config, provider = result
                video_config = {
                    "model": config.model_name,
                    "base_url": provider.base_url,
                    "api_key": provider.api_key,
                    "provider_type": provider.provider_type,
                    "extra_params": config.extra_params or {},
                }
                self._cache[cache_key] = video_config
                return video_config
        finally:
            db.close()

        return {
            "model": "",
            "base_url": "",
            "api_key": "",
            "provider_type": "volcengine",
        }

    def get_video_r2v_config(self) -> Dict[str, Any]:
        """获取参考生视频模型配置"""
        cache_key = "video_r2v"
        if cache_key in self._cache:
            return self._cache[cache_key]

        db = self._get_db()
        try:
            result = self._get_active_config(ModelType.VIDEO_R2V, db)
            
            if result:
                config, provider = result
                video_config = {
                    "model": config.model_name,
                    "base_url": provider.base_url,
                    "api_key": provider.api_key,
                    "provider_type": provider.provider_type,
                    "extra_params": config.extra_params or {},
                }
                self._cache[cache_key] = video_config
                return video_config
        finally:
            db.close()

        return {
            "model": "",
            "base_url": "",
            "api_key": "",
            "provider_type": "volcengine",
        }

    def create_openai_client(self, model_type: str = ModelType.LLM) -> AsyncOpenAI:
        """创建OpenAI兼容客户端"""
        config = self.get_llm_config(model_type)
        
        if config.get("api_type") == "azure":
            return AsyncAzureOpenAI(
                base_url=config["base_url"],
                api_key=config["api_key"],
                api_version=config.get("api_version", ""),
            )
        else:
            return AsyncOpenAI(
                api_key=config["api_key"],
                base_url=config["base_url"],
            )

    def get_all_configs_by_type(self, model_type: str) -> list:
        """获取指定类型的所有配置"""
        db = self._get_db()
        try:
            configs = db.query(ModelConfig).filter(
                ModelConfig.model_type == model_type
            ).all()
            
            result = []
            for config in configs:
                provider = db.query(ModelProvider).filter(
                    ModelProvider.id == config.provider_id
                ).first()
                
                if provider:
                    result.append({
                        "id": config.id,
                        "name": config.name,
                        "model_name": config.model_name,
                        "provider_name": provider.name,
                        "provider_type": provider.provider_type,
                        "is_active": config.is_active,
                        "is_default": config.is_default,
                    })
            return result
        finally:
            db.close()


# 全局单例
model_factory = ModelFactory()
