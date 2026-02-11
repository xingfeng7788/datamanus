"""
模型配置数据库模型
支持多厂商、多类型模型配置，包括：
- 大语言模型 (LLM)
- 多模态模型 (VL)
- 语音识别模型 (ASR)
- 语音合成模型 (TTS)
- 图像生成模型 (IMAGE_GEN)
- 嵌入模型 (EMBEDDING)
- 重排序模型 (RERANK)
"""

from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, Enum as SQLEnum, JSON
from sqlalchemy.dialects.mysql import LONGTEXT
from src.database import Base
from src.utils.datetime_utils import get_cst_now
import enum


class ModelType(str, enum.Enum):
    """模型类型枚举"""
    LLM = "llm"                    # 大语言模型
    REASONING = "reasoning"        # 推理模型
    VL = "vl"                      # 视觉语言模型
    ASR = "asr"                    # 语音识别
    TTS = "tts"                    # 语音合成
    IMAGE_GEN = "image_gen"        # 图像生成
    IMAGE_EDIT = "image_edit"      # 图像编辑
    VIDEO_T2V = "video_t2v"        # 文生视频
    VIDEO_I2V = "video_i2v"        # 图生视频
    VIDEO_R2V = "video_r2v"        # 参考生视频
    EMBEDDING = "embedding"        # 嵌入模型
    RERANK = "rerank"              # 重排序模型


class ProviderType(str, enum.Enum):
    """厂商协议类型"""
    OPENAI = "openai"              # OpenAI兼容协议
    AZURE = "azure"                # Azure OpenAI
    ANTHROPIC = "anthropic"        # Anthropic Claude
    DASHSCOPE = "dashscope"        # 阿里云灵积
    VOLCENGINE = "volcengine"      # 火山引擎
    TENCENT = "tencent"            # 腾讯云
    BAIDU = "baidu"                # 百度云
    XUNFEI = "xunfei"              # 讯飞
    OLLAMA = "ollama"              # Ollama本地
    CUSTOM = "custom"              # 自定义


class ModelProvider(Base):
    """模型厂商配置表"""
    __tablename__ = "model_providers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True, nullable=False, comment="厂商名称")
    provider_type = Column(String(50), nullable=False, comment="厂商协议类型")
    api_key = Column(String(512), nullable=True, comment="API密钥")
    api_secret = Column(String(512), nullable=True, comment="API密钥(部分厂商需要)")
    base_url = Column(String(512), nullable=True, comment="API基础URL")
    api_version = Column(String(50), nullable=True, comment="API版本(Azure等需要)")
    extra_config = Column(JSON, nullable=True, comment="额外配置(JSON格式)")
    description = Column(Text, nullable=True, comment="描述")
    is_active = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(DateTime(timezone=True), default=get_cst_now)
    updated_at = Column(DateTime(timezone=True), default=get_cst_now, onupdate=get_cst_now)


class ModelConfig(Base):
    """模型配置表"""
    __tablename__ = "model_configs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), index=True, nullable=False, comment="配置名称")
    model_type = Column(String(50), nullable=False, comment="模型类型")
    provider_id = Column(Integer, nullable=False, comment="关联的厂商ID")
    model_name = Column(String(200), nullable=False, comment="模型名称/ID")
    
    # LLM相关配置
    max_tokens = Column(Integer, default=4096, comment="最大token数")
    max_input_tokens = Column(Integer, nullable=True, comment="最大输入token数")
    temperature = Column(String(10), default="0.7", comment="温度参数")
    
    # 嵌入模型配置
    embedding_dims = Column(Integer, nullable=True, comment="嵌入维度")
    
    # 语音模型配置
    voice_id = Column(String(100), nullable=True, comment="语音ID(TTS)")
    cluster_id = Column(String(100), nullable=True, comment="集群ID(ASR)")
    
    # 通用配置
    extra_params = Column(JSON, nullable=True, comment="额外参数(JSON格式)")
    description = Column(Text, nullable=True, comment="描述")
    
    # 状态
    is_active = Column(Boolean, default=False, comment="是否为当前生效配置")
    is_default = Column(Boolean, default=False, comment="是否为默认配置")
    
    created_at = Column(DateTime(timezone=True), default=get_cst_now)
    updated_at = Column(DateTime(timezone=True), default=get_cst_now, onupdate=get_cst_now)
