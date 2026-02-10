# 模型配置管理指南

## 概述

模型配置管理功能允许您在后台管理界面中配置和管理各种AI模型，包括：

- **大语言模型 (LLM)** - 通用对话和文本生成
- **推理模型 (Reasoning)** - 复杂推理任务
- **视觉语言模型 (VL)** - 图像理解和多模态
- **语音识别 (ASR)** - 语音转文字
- **语音合成 (TTS)** - 文字转语音
- **图像生成 (Image Gen)** - 文生图
- **图像编辑 (Image Edit)** - 图像修改
- **嵌入模型 (Embedding)** - 文本向量化
- **重排序模型 (Rerank)** - 搜索结果重排序

## 功能特点

1. **多厂商支持** - 支持OpenAI、Azure、阿里云、火山引擎等多种厂商
2. **动态切换** - 可以在不重启服务的情况下切换模型配置
3. **配置缓存** - 自动缓存配置，减少数据库查询
4. **回退机制** - 如果数据库中没有配置，自动回退到环境变量

## 使用方法

### 1. 访问管理界面

登录后台管理系统，在左侧菜单中点击"模型配置"。

### 2. 添加厂商

首先需要添加模型厂商：

1. 切换到"厂商管理"标签
2. 点击"添加厂商"
3. 填写厂商信息：
   - 厂商名称（如：阿里云灵积）
   - 协议类型（如：OpenAI兼容）
   - API密钥
   - API基础URL

### 3. 添加模型配置

添加厂商后，可以添加具体的模型配置：

1. 切换到"模型配置"标签
2. 点击"添加配置"
3. 填写配置信息：
   - 配置名称
   - 模型类型
   - 选择厂商
   - 模型名称/ID
   - 其他参数（如温度、最大Token数等）

### 4. 激活配置

每种模型类型只能有一个激活的配置：

1. 在配置列表中找到要激活的配置
2. 点击"激活"按钮（✓图标）
3. 该配置将立即生效

### 5. 测试配置

在激活前可以测试配置是否可用：

1. 点击"测试"按钮（▶图标）
2. 系统会尝试调用模型并返回结果

## 代码集成

### 使用 llm_service

```python
from src.service.llm_service import (
    get_llm_client,
    get_vl_client,
    get_embedding_client,
    get_tts_config,
    get_asr_config,
)

# 获取LLM客户端
client = get_llm_client()
response = client.chat.completions.create(
    model="auto",  # 模型名称会从配置中自动获取
    messages=[{"role": "user", "content": "Hello"}]
)

# 获取视觉语言模型客户端
vl_client = get_vl_client()

# 获取TTS配置
tts_config = get_tts_config()
print(f"TTS模型: {tts_config['model']}")
```

### 使用 model_factory

```python
from src.service.model_factory import model_factory
from src.models.model_config import ModelType

# 获取LLM配置
config = model_factory.get_llm_config(ModelType.LLM)
print(f"当前LLM模型: {config['model']}")

# 获取嵌入模型配置
embed_config = model_factory.get_embedding_config()
print(f"嵌入维度: {embed_config['dims']}")

# 清除缓存（配置更新后）
model_factory.clear_cache()
```

## 数据库表结构

### model_providers（模型厂商表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| name | VARCHAR(100) | 厂商名称 |
| provider_type | VARCHAR(50) | 协议类型 |
| api_key | VARCHAR(512) | API密钥 |
| api_secret | VARCHAR(512) | API密钥（部分厂商需要） |
| base_url | VARCHAR(512) | API基础URL |
| api_version | VARCHAR(50) | API版本 |
| extra_config | JSON | 额外配置 |
| is_active | BOOLEAN | 是否启用 |

### model_configs（模型配置表）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT | 主键 |
| name | VARCHAR(100) | 配置名称 |
| model_type | VARCHAR(50) | 模型类型 |
| provider_id | INT | 关联厂商ID |
| model_name | VARCHAR(200) | 模型名称/ID |
| max_tokens | INT | 最大Token数 |
| temperature | VARCHAR(10) | 温度参数 |
| embedding_dims | INT | 嵌入维度 |
| voice_id | VARCHAR(100) | 语音ID（TTS） |
| cluster_id | VARCHAR(100) | 集群ID（ASR） |
| extra_params | JSON | 额外参数 |
| is_active | BOOLEAN | 是否为当前生效配置 |

## 初始化数据库表

如果表不存在，可以运行以下命令创建：

```bash
python -m src.scripts.init_model_tables
```

或者重启应用，表会自动创建。

## 注意事项

1. **API密钥安全** - API密钥存储在数据库中，请确保数据库安全
2. **缓存刷新** - 修改配置后，系统会自动清除缓存
3. **回退机制** - 如果数据库中没有激活的配置，系统会使用环境变量中的配置
4. **测试功能** - 建议在激活配置前先进行测试
