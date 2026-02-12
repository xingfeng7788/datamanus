"""
模型配置管理API
提供模型厂商和模型配置的CRUD接口
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from datetime import datetime

from src.database import get_db
from src.models.user import User
from src.models.model_config import ModelProvider, ModelConfig, ModelType, ProviderType
from src.api.dependencies import get_current_user
from src.service.model_factory import model_factory

router = APIRouter(prefix="/api/admin/models", tags=["model-config"])


# Dependency to check for admin
def get_admin_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限"
        )
    return current_user


# ==================== Pydantic Schemas ====================

class ProviderCreate(BaseModel):
    name: str = Field(..., description="厂商名称")
    provider_type: str = Field(..., description="厂商协议类型")
    api_key: Optional[str] = Field(None, description="API密钥")
    api_secret: Optional[str] = Field(None, description="API密钥(部分厂商需要)")
    base_url: Optional[str] = Field(None, description="API基础URL")
    api_version: Optional[str] = Field(None, description="API版本")
    extra_config: Optional[dict] = Field(None, description="额外配置")
    description: Optional[str] = Field(None, description="描述")
    is_active: bool = Field(True, description="是否启用")


class ProviderResponse(ProviderCreate):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ModelConfigCreate(BaseModel):
    name: str = Field(..., description="配置名称")
    model_type: str = Field(..., description="模型类型")
    provider_id: int = Field(..., description="关联的厂商ID")
    model_name: str = Field(..., description="模型名称/ID")
    max_tokens: Optional[int] = Field(4096, description="最大token数")
    max_input_tokens: Optional[int] = Field(None, description="最大输入token数")
    temperature: Optional[str] = Field("0.7", description="温度参数")
    embedding_dims: Optional[int] = Field(None, description="嵌入维度")
    voice_id: Optional[str] = Field(None, description="语音ID(TTS)")
    cluster_id: Optional[str] = Field(None, description="集群ID(ASR)")
    extra_params: Optional[dict] = Field(None, description="额外参数")
    description: Optional[str] = Field(None, description="描述")
    is_active: bool = Field(False, description="是否为当前生效配置")
    is_default: bool = Field(False, description="是否为默认配置")


class ModelConfigResponse(ModelConfigCreate):
    id: int
    created_at: datetime
    updated_at: datetime
    provider_name: Optional[str] = None
    provider_type: Optional[str] = None

    class Config:
        from_attributes = True


class ModelTypeInfo(BaseModel):
    value: str
    label: str
    description: str


class ProviderTypeInfo(BaseModel):
    value: str
    label: str
    description: str


# ==================== Provider APIs ====================

@router.get("/providers", response_model=List[ProviderResponse])
def list_providers(
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """获取所有模型厂商"""
    return db.query(ModelProvider).order_by(ModelProvider.id.desc()).all()


@router.post("/providers", response_model=ProviderResponse)
def create_provider(
    provider: ProviderCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """创建模型厂商"""
    # 检查名称是否重复
    existing = db.query(ModelProvider).filter(ModelProvider.name == provider.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="厂商名称已存在")
    
    db_provider = ModelProvider(**provider.model_dump())
    db.add(db_provider)
    db.commit()
    db.refresh(db_provider)
    
    # 清除缓存
    model_factory.clear_cache()
    
    return db_provider


@router.get("/providers/{provider_id}", response_model=ProviderResponse)
def get_provider(
    provider_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """获取单个厂商详情"""
    provider = db.query(ModelProvider).filter(ModelProvider.id == provider_id).first()
    if not provider:
        raise HTTPException(status_code=404, detail="厂商不存在")
    return provider


@router.put("/providers/{provider_id}", response_model=ProviderResponse)
def update_provider(
    provider_id: int,
    provider: ProviderCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """更新模型厂商"""
    db_provider = db.query(ModelProvider).filter(ModelProvider.id == provider_id).first()
    if not db_provider:
        raise HTTPException(status_code=404, detail="厂商不存在")
    
    # 检查名称是否与其他厂商重复
    existing = db.query(ModelProvider).filter(
        ModelProvider.name == provider.name,
        ModelProvider.id != provider_id
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="厂商名称已存在")
    
    for key, value in provider.model_dump().items():
        setattr(db_provider, key, value)
    
    db.commit()
    db.refresh(db_provider)
    
    # 清除缓存
    model_factory.clear_cache()
    
    return db_provider


@router.delete("/providers/{provider_id}")
def delete_provider(
    provider_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """删除模型厂商"""
    provider = db.query(ModelProvider).filter(ModelProvider.id == provider_id).first()
    if not provider:
        raise HTTPException(status_code=404, detail="厂商不存在")
    
    # 检查是否有关联的模型配置
    configs = db.query(ModelConfig).filter(ModelConfig.provider_id == provider_id).count()
    if configs > 0:
        raise HTTPException(status_code=400, detail=f"该厂商下有 {configs} 个模型配置，请先删除")
    
    db.delete(provider)
    db.commit()
    
    # 清除缓存
    model_factory.clear_cache()
    
    return {"message": "删除成功"}


# ==================== Model Config APIs ====================

@router.get("/configs", response_model=List[ModelConfigResponse])
def list_model_configs(
    model_type: Optional[str] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """获取所有模型配置"""
    query = db.query(ModelConfig)
    if model_type:
        query = query.filter(ModelConfig.model_type == model_type)
    
    configs = query.order_by(ModelConfig.model_type, ModelConfig.id.desc()).all()
    
    # 添加厂商信息
    result = []
    for config in configs:
        config_dict = {
            "id": config.id,
            "name": config.name,
            "model_type": config.model_type,
            "provider_id": config.provider_id,
            "model_name": config.model_name,
            "max_tokens": config.max_tokens,
            "max_input_tokens": config.max_input_tokens,
            "temperature": config.temperature,
            "embedding_dims": config.embedding_dims,
            "voice_id": config.voice_id,
            "cluster_id": config.cluster_id,
            "extra_params": config.extra_params,
            "description": config.description,
            "is_active": config.is_active,
            "is_default": config.is_default,
            "created_at": config.created_at,
            "updated_at": config.updated_at,
        }
        
        provider = db.query(ModelProvider).filter(ModelProvider.id == config.provider_id).first()
        if provider:
            config_dict["provider_name"] = provider.name
            config_dict["provider_type"] = provider.provider_type
        
        result.append(config_dict)
    
    return result


@router.post("/configs", response_model=ModelConfigResponse)
def create_model_config(
    config: ModelConfigCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """创建模型配置"""
    # 验证厂商存在
    provider = db.query(ModelProvider).filter(ModelProvider.id == config.provider_id).first()
    if not provider:
        raise HTTPException(status_code=400, detail="关联的厂商不存在")
    
    # 如果设置为激活，先取消同类型其他配置的激活状态
    if config.is_active:
        db.query(ModelConfig).filter(
            ModelConfig.model_type == config.model_type,
            ModelConfig.is_active == True
        ).update({"is_active": False})
    
    db_config = ModelConfig(**config.model_dump())
    db.add(db_config)
    db.commit()
    db.refresh(db_config)
    
    # 清除缓存
    model_factory.clear_cache()
    
    # 添加厂商信息
    result = ModelConfigResponse(
        **{k: v for k, v in db_config.__dict__.items() if not k.startswith('_')},
        provider_name=provider.name,
        provider_type=provider.provider_type
    )
    
    return result


@router.get("/configs/{config_id}", response_model=ModelConfigResponse)
def get_model_config(
    config_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """获取单个模型配置详情"""
    config = db.query(ModelConfig).filter(ModelConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    
    provider = db.query(ModelProvider).filter(ModelProvider.id == config.provider_id).first()
    
    result = {
        **{k: v for k, v in config.__dict__.items() if not k.startswith('_')},
        "provider_name": provider.name if provider else None,
        "provider_type": provider.provider_type if provider else None,
    }
    
    return result


@router.put("/configs/{config_id}", response_model=ModelConfigResponse)
def update_model_config(
    config_id: int,
    config: ModelConfigCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """更新模型配置"""
    db_config = db.query(ModelConfig).filter(ModelConfig.id == config_id).first()
    if not db_config:
        raise HTTPException(status_code=404, detail="配置不存在")
    
    # 验证厂商存在
    provider = db.query(ModelProvider).filter(ModelProvider.id == config.provider_id).first()
    if not provider:
        raise HTTPException(status_code=400, detail="关联的厂商不存在")
    
    # 如果设置为激活，先取消同类型其他配置的激活状态
    if config.is_active:
        db.query(ModelConfig).filter(
            ModelConfig.model_type == config.model_type,
            ModelConfig.is_active == True,
            ModelConfig.id != config_id
        ).update({"is_active": False})
    
    for key, value in config.model_dump().items():
        setattr(db_config, key, value)
    
    db.commit()
    db.refresh(db_config)
    
    # 清除缓存
    model_factory.clear_cache()
    
    result = ModelConfigResponse(
        **{k: v for k, v in db_config.__dict__.items() if not k.startswith('_')},
        provider_name=provider.name,
        provider_type=provider.provider_type
    )
    
    return result


@router.delete("/configs/{config_id}")
def delete_model_config(
    config_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """删除模型配置"""
    config = db.query(ModelConfig).filter(ModelConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    
    db.delete(config)
    db.commit()
    
    # 清除缓存
    model_factory.clear_cache()
    
    return {"message": "删除成功"}


@router.post("/configs/{config_id}/activate")
def activate_model_config(
    config_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """激活指定的模型配置"""
    config = db.query(ModelConfig).filter(ModelConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    
    # 取消同类型其他配置的激活状态
    db.query(ModelConfig).filter(
        ModelConfig.model_type == config.model_type,
        ModelConfig.is_active == True
    ).update({"is_active": False})
    
    # 激活当前配置
    config.is_active = True
    db.commit()
    
    # 清除缓存
    model_factory.clear_cache()
    
    return {"message": f"已激活配置: {config.name}"}


@router.post("/configs/{config_id}/test")
async def test_model_config(
    config_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """测试模型配置是否可用"""
    config = db.query(ModelConfig).filter(ModelConfig.id == config_id).first()
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    
    provider = db.query(ModelProvider).filter(ModelProvider.id == config.provider_id).first()
    if not provider:
        raise HTTPException(status_code=400, detail="关联的厂商不存在")
    
    try:
        # 根据模型类型进行不同的测试
        if config.model_type in [ModelType.LLM, ModelType.REASONING, ModelType.VL]:
            # 测试LLM类模型
            from openai import AsyncOpenAI, AsyncAzureOpenAI
            
            if provider.provider_type == ProviderType.AZURE:
                client = AsyncAzureOpenAI(
                    base_url=provider.base_url,
                    api_key=provider.api_key,
                    api_version=provider.api_version or "",
                )
            else:
                client = AsyncOpenAI(
                    api_key=provider.api_key,
                    base_url=provider.base_url,
                )
            
            # 推理模型通常只支持流式模式
            if config.model_type == ModelType.REASONING:
                response_text = ""
                stream = await client.chat.completions.create(
                    model=config.model_name,
                    messages=[{"role": "user", "content": "Hello, this is a test. Reply with 'OK'."}],
                    max_tokens=10,
                    stream=True,
                )
                async for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        response_text += chunk.choices[0].delta.content
                
                return {
                    "status": "success",
                    "message": "连接成功",
                    "response": response_text or "No response"
                }
            else:
                response = await client.chat.completions.create(
                    model=config.model_name,
                    messages=[{"role": "user", "content": "Hello, this is a test. Reply with 'OK'."}],
                    max_tokens=10,
                )
                
                return {
                    "status": "success",
                    "message": "连接成功",
                    "response": response.choices[0].message.content if response.choices else "No response"
                }
        
        elif config.model_type == ModelType.EMBEDDING:
            # 测试嵌入模型
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(
                api_key=provider.api_key,
                base_url=provider.base_url,
            )
            
            response = await client.embeddings.create(
                model=config.model_name,
                input="test",
            )
            
            return {
                "status": "success",
                "message": "连接成功",
                "dims": len(response.data[0].embedding) if response.data else 0
            }
        
        elif config.model_type == ModelType.IMAGE_GEN:
            # 测试图像生成模型
            from src.service.image.factory import ImageFactory
            
            img_config = {
                "model": config.model_name,
                "base_url": provider.base_url,
                "api_key": provider.api_key,
                "provider_type": provider.provider_type,
                "extra_params": config.extra_params or {},
            }
            
            img_provider = ImageFactory.get_image_gen_provider(img_config)
            if not img_provider:
                return {
                    "status": "error",
                    "message": "无法创建图像服务提供者"
                }
            
            import uuid
            import os
            test_filename = f"_test_{uuid.uuid4().hex[:8]}.png"
            result = img_provider.text_to_image(
                prompt="A simple red circle on white background, minimal, test image",
                filename=test_filename,
                image_count=1,
                size="512x512",
            )
            
            # 清理测试文件
            for f in result.saved_files:
                if os.path.exists(f):
                    os.remove(f)
            
            if result.success:
                return {
                    "status": "success",
                    "message": "连接成功，图像生成测试通过"
                }
            else:
                return {
                    "status": "error",
                    "message": f"测试失败: {result.error}"
                }
        
        elif config.model_type == ModelType.IMAGE_EDIT:
            # 测试图像编辑模型
            from src.service.image.factory import ImageFactory
            import os
            import uuid
            
            # 使用项目根目录的测试图片
            test_input_image = "demo-pic.jpg"
            if not os.path.exists(test_input_image):
                return {
                    "status": "warning",
                    "message": "测试图片 demo-pic.jpg 不存在，跳过实际调用测试"
                }
            
            img_config = {
                "model": config.model_name,
                "base_url": provider.base_url,
                "api_key": provider.api_key,
                "provider_type": provider.provider_type,
                "extra_params": config.extra_params or {},
            }
            
            img_provider = ImageFactory.get_image_edit_provider(img_config)
            if not img_provider:
                return {
                    "status": "error",
                    "message": "无法创建图像服务提供者"
                }
            
            test_filename = f"_test_{uuid.uuid4().hex[:8]}.png"
            result = img_provider.image_to_image(
                image_path=test_input_image,
                prompt="Add a subtle warm filter to the image",
                filename=test_filename,
            )
            
            # 清理测试文件
            for f in result.saved_files:
                if os.path.exists(f):
                    os.remove(f)
            
            if result.success:
                return {
                    "status": "success",
                    "message": "连接成功，图像编辑测试通过"
                }
            else:
                return {
                    "status": "error",
                    "message": f"测试失败: {result.error}"
                }
        
        elif config.model_type == ModelType.VIDEO_T2V:
            # 测试文生视频模型 - 完整测试视频生成
            from src.service.video.factory import VideoFactory
            import uuid
            import os
            
            video_config = {
                "model": config.model_name,
                "base_url": provider.base_url,
                "api_key": provider.api_key,
                "provider_type": provider.provider_type,
                "extra_params": config.extra_params or {},
            }
            
            video_provider = VideoFactory.get_t2v_provider(video_config)
            if not video_provider:
                return {
                    "status": "error",
                    "message": "无法创建视频服务提供者"
                }
            
            test_filename = f"_test_{uuid.uuid4().hex[:8]}.mp4"
            result = video_provider.text_to_video(
                prompt="A simple test video with gentle motion",
                filename=test_filename,
                duration=5,
            )
            
            # 清理测试文件
            if result.video_path and os.path.exists(result.video_path):
                os.remove(result.video_path)
            
            if result.success:
                return {
                    "status": "success",
                    "message": f"连接成功，视频生成测试通过 (task_id: {result.task_id})"
                }
            else:
                return {
                    "status": "error",
                    "message": f"测试失败: {result.error}"
                }
        
        elif config.model_type == ModelType.VIDEO_I2V:
            # 测试图生视频模型 - 完整测试视频生成
            import os
            import uuid
            
            test_input_image = "demo-pic.jpg"
            if not os.path.exists(test_input_image):
                return {
                    "status": "warning",
                    "message": "测试图片 demo-pic.jpg 不存在，跳过实际调用测试"
                }
            
            from src.service.video.factory import VideoFactory
            
            video_config = {
                "model": config.model_name,
                "base_url": provider.base_url,
                "api_key": provider.api_key,
                "provider_type": provider.provider_type,
                "extra_params": config.extra_params or {},
            }
            
            video_provider = VideoFactory.get_i2v_provider(video_config)
            if not video_provider:
                return {
                    "status": "error",
                    "message": "无法创建视频服务提供者"
                }
            
            test_filename = f"_test_{uuid.uuid4().hex[:8]}.mp4"
            result = video_provider.image_to_video(
                prompt="A simple test video with gentle motion",
                filename=test_filename,
                first_frame_path=test_input_image,
                duration=5,
            )
            
            # 清理测试文件
            if result.video_path and os.path.exists(result.video_path):
                os.remove(result.video_path)
            
            if result.success:
                return {
                    "status": "success",
                    "message": f"连接成功，视频生成测试通过 (task_id: {result.task_id})"
                }
            else:
                return {
                    "status": "error",
                    "message": f"测试失败: {result.error}"
                }
        
        elif config.model_type == ModelType.VIDEO_R2V:
            # 测试参考生视频模型 - 完整测试视频生成
            import os
            import uuid
            
            test_input_image = "demo-pic.jpg"
            if not os.path.exists(test_input_image):
                return {
                    "status": "warning",
                    "message": "测试图片 demo-pic.jpg 不存在，跳过实际调用测试"
                }
            
            from src.service.video.factory import VideoFactory
            
            video_config = {
                "model": config.model_name,
                "base_url": provider.base_url,
                "api_key": provider.api_key,
                "provider_type": provider.provider_type,
                "extra_params": config.extra_params or {},
            }
            
            video_provider = VideoFactory.get_r2v_provider(video_config)
            if not video_provider:
                return {
                    "status": "error",
                    "message": "无法创建视频服务提供者"
                }
            
            test_filename = f"_test_{uuid.uuid4().hex[:8]}.mp4"
            result = video_provider.reference_to_video(
                prompt="A simple test video with gentle motion",
                filename=test_filename,
                reference_paths=[test_input_image],
                duration=5,
            )
            
            # 清理测试文件
            if result.video_path and os.path.exists(result.video_path):
                os.remove(result.video_path)
            
            if result.success:
                return {
                    "status": "success",
                    "message": f"连接成功，视频生成测试通过 (task_id: {result.task_id})"
                }
            else:
                return {
                    "status": "error",
                    "message": f"测试失败: {result.error}"
                }
        
        else:
            # 其他类型暂不支持测试
            return {
                "status": "warning",
                "message": f"暂不支持测试 {config.model_type} 类型的模型"
            }
            
    except Exception as e:
        return {
            "status": "error",
            "message": f"测试失败: {str(e)}"
        }


# ==================== Enum Info APIs ====================

@router.get("/types", response_model=List[ModelTypeInfo])
def get_model_types(_: User = Depends(get_admin_user)):
    """获取所有模型类型（不包含ASR和TTS，语音配置从环境变量获取）"""
    return [
        {"value": ModelType.LLM, "label": "大语言模型", "description": "通用对话和文本生成"},
        {"value": ModelType.REASONING, "label": "推理模型", "description": "复杂推理任务"},
        {"value": ModelType.VL, "label": "视觉语言模型", "description": "图像理解和多模态"},
        {"value": ModelType.IMAGE_GEN, "label": "图像生成", "description": "文生图"},
        {"value": ModelType.IMAGE_EDIT, "label": "图像编辑", "description": "图像修改"},
        {"value": ModelType.VIDEO_T2V, "label": "文生视频", "description": "文本生成视频"},
        {"value": ModelType.VIDEO_I2V, "label": "图生视频", "description": "图片生成视频"},
        {"value": ModelType.VIDEO_R2V, "label": "参考生视频", "description": "参考视频生成视频"},
        {"value": ModelType.EMBEDDING, "label": "嵌入模型", "description": "文本向量化"},
        {"value": ModelType.RERANK, "label": "重排序模型", "description": "搜索结果重排序"},
    ]


@router.get("/provider-types", response_model=List[ProviderTypeInfo])
def get_provider_types(_: User = Depends(get_admin_user)):
    """获取所有厂商协议类型"""
    return [
        {"value": ProviderType.OPENAI, "label": "OpenAI兼容", "description": "OpenAI API兼容协议"},
        {"value": ProviderType.AZURE, "label": "Azure OpenAI", "description": "微软Azure OpenAI服务"},
        {"value": ProviderType.ANTHROPIC, "label": "Anthropic", "description": "Claude系列模型"},
        {"value": ProviderType.DASHSCOPE, "label": "阿里云灵积", "description": "通义千问等模型"},
        {"value": ProviderType.VOLCENGINE, "label": "火山引擎", "description": "豆包等模型"},
        {"value": ProviderType.TENCENT, "label": "腾讯云", "description": "混元等模型"},
        {"value": ProviderType.BAIDU, "label": "百度云", "description": "文心一言等模型"},
        {"value": ProviderType.XUNFEI, "label": "讯飞", "description": "星火等模型"},
        {"value": ProviderType.OLLAMA, "label": "Ollama", "description": "本地部署模型"},
        {"value": ProviderType.CUSTOM, "label": "自定义", "description": "其他自定义协议"},
    ]


@router.get("/active-configs")
def get_active_configs(
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """获取所有类型的当前激活配置"""
    result = {}
    
    for model_type in ModelType:
        config = db.query(ModelConfig).filter(
            ModelConfig.model_type == model_type.value,
            ModelConfig.is_active == True
        ).first()
        
        if config:
            provider = db.query(ModelProvider).filter(ModelProvider.id == config.provider_id).first()
            result[model_type.value] = {
                "config_id": config.id,
                "config_name": config.name,
                "model_name": config.model_name,
                "provider_name": provider.name if provider else None,
            }
        else:
            result[model_type.value] = None
    
    return result


@router.post("/clear-cache")
def clear_model_cache(_: User = Depends(get_admin_user)):
    """清除模型配置缓存"""
    model_factory.clear_cache()
    return {"message": "缓存已清除"}
