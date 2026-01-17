# DataManus

Datamanus 是一个社区驱动的 AI 自动化框架，它建立在开源社区的卓越工作基础之上。我们的目标是将语言模型与专业工具（如网络搜索、爬虫和 Python 代码执行）相结合，同时回馈让这一切成为可能的社区。

## 目录
- [功能特性概览](#功能特性概览)
- [架构](#架构)
- [快速开始](#快速开始)
- [安装设置](#安装设置)
    - [Docker 部署 (推荐)](#docker-部署-推荐)
    - [本地开发](#本地开发)
- [配置](#配置)
- [使用方法](#使用方法)
- [贡献](#贡献)
- [许可证](#许可证)

## 🌟 功能特性概览

DataManus 提供了一套完整的多智能体协作与数据分析平台。以下是系统核心功能概览：

### 1. 仪表盘 (Dashboard)
全局监控系统运行状态、知识图谱统计及用户活跃度。
![仪表盘](docs/仪表盘.jpg)

### 2. 智能对话与多模态能力 (Multimodal Chat)
内置强大的多模态对话系统，支持文本、图片理解及生成。

- **文生图与图生图**：支持通过文字描述生成图片，或基于现有图片进行创作。
  ![文生图](docs/聊天-多模态-文生图.jpg)
  ![图生图](docs/多模态-图生图.jpg)

- **图片理解**：具备强大的视觉分析能力，可对上传图片进行深度解读。
  ![图片理解](docs/多模态-图片理解.jpg)

### 3. 深度数据分析 (Deep Data Analysis)
内置专业数据分析师智能体，支持对 CSV/Excel 等文件进行自动化清洗、分析、可视化及预测。

- **自动化分析报表**：
  ![数据分析](docs/数据分析-1.jpg)
  ![数据分析](docs/数据分析-3.jpg)

- **预测性分析**：
  ![预测分析](docs/预测分析.jpg)

- **多模态混合分析**：支持结合文本、数据文件与图片进行综合推理。
  ![混合分析](docs/多模态与数据混合分析.jpg)

### 4. 知识图谱引擎 (Knowledge Graph Engine)
基于 Graphiti 构建的企业级知识图谱，支持非结构化文件导入与结构化数据库连接。

- **图谱可视化**：
  ![知识图谱](docs/知识图谱.jpg)
  ![知识图谱预览](docs/知识图谱预览.jpg)

- **多源数据导入**：支持文件上传与数据库直连构建图谱。
  ![知识图谱导入](docs/知识图谱-导入文件.jpg)
  ![混合分析](docs/文件-数据库混合分析.jpg)

### 5. 用户与系统管理 (Management)
完善的后台管理系统，支持用户画像分析、权限管理及系统全局配置。

- **用户画像**：
  ![用户画像](docs/用户画像.jpg)

- **系统配置与数据源**：
  ![系统配置](docs/系统配置.jpg)
  ![数据源](docs/数据源.jpg)

### 6. 互联网神经搜索 (Neural Search)
集成 Jina/Tavily 等神经搜索技术，提供精准的互联网信息检索与总结。
![神经搜索](docs/互联网神经搜索.jpg)

---

## 架构

Datamanus 实现了一个分层的多智能体系统，其中有一个主管智能体协调专门的智能体来完成复杂任务：

![Datamanus 架构](docs/jiagoutu.drawio.png)

系统由以下智能体协同工作：

1. **协调员（Coordinator）**：工作流程的入口点，处理初始交互并路由任务
2. **规划员（Planner）**：分析任务并制定执行策略
3. **主管（Supervisor）**：监督和管理其他智能体的执行
4. **研究员（Researcher）**：收集和分析信息
5. **程序员（Coder）**：负责代码生成和修改
6. **浏览器（Browser）**：整合 OpenManus 浏览器能力，执行高级网页浏览和信息检索
7. **汇报员（Reporter）**：生成工作流结果的报告和总结
8. **数据分析师（Data Analyst）**：专注于数据处理、清洗和分析任务
9. **多模态（Multi-modal）**：专注于多模态任务 图/文生成与分析
![workflow.jpeg](docs/workflow.jpeg)

## 快速开始 (本地开发)

```bash
# 克隆仓库
git clone https://github.com/Datamanus/Datamanus.git
cd Datamanus

# 用uv创建并激活虚拟环境
uv python install 3.12
uv venv --python 3.12

source .venv/bin/activate  # Windows系统使用: .venv\Scripts\activate

# 安装依赖
uv sync

# 配置环境
cp .env.example .env
# 编辑 .env 文件，填入你的 API 密钥

# 运行后端
uv run main.py
```

## 安装设置

### Docker 部署 (推荐)

DataManus 提供了一键式 Docker 部署方案，包含前端、后端、MySQL 数据库及 Neo4j 图数据库。

1. **配置环境变量**：
   复制 `.env.example` 为 `.env` 并填入必要的 API Key。
   ```bash
   cp .env.example .env
   ```

2. **启动服务**：
   ```bash
   docker compose up -d --build
   ```

3. **访问应用**：
   - 前端页面：http://localhost:3000
   - 后端 API：http://localhost:8000
   - Neo4j 控制台：http://localhost:7474

### 本地开发

**前置要求**
- [uv](https://github.com/astral-sh/uv) 包管理器
- Node.js & npm (用于前端)
- Docker (用于数据库)

**步骤**：
1. 启动数据库依赖 (MySQL, Neo4j)：
   ```bash
   docker compose up -d db neo4j
   ```
2. 启动后端 (参考快速开始)。
3. 启动前端：
   ```bash
   cd web
   npm install
   npm run dev
   ```

### 配置

Datamanus 使用三层 LLM 系统，分别用于推理、基础任务和视觉语言任务。在项目根目录创建 `.env` 文件并配置以下环境变量：

```ini
# 推理 LLM 配置（用于复杂推理任务）
REASONING_MODEL=your_reasoning_model
REASONING_API_KEY=your_reasoning_api_key
REASONING_BASE_URL=your_custom_base_url  # 可选

# 基础 LLM 配置（用于简单任务）
BASIC_MODEL=your_basic_model
BASIC_API_KEY=your_basic_api_key
BASIC_BASE_URL=your_custom_base_url  # 可选

# 视觉语言 LLM 配置（用于涉及图像的任务）
VL_MODEL=your_vl_model
VL_API_KEY=your_vl_api_key
VL_BASE_URL=your_custom_base_url  # 可选

# 工具 API 密钥
TAVILY_API_KEY=your_tavily_api_key
JINA_API_KEY=your_jina_api_key  # 可选
```

## 开发

### 测试

运行测试套件：

```bash
# 运行所有测试
make test

# 运行特定测试文件
pytest tests/integration/test_workflow.py

# 运行覆盖率测试
make coverage
```

### 代码质量

```bash
# 运行代码检查
make lint

# 格式化代码
make format
```

## 贡献

欢迎提交 Pull Request 或 Issue！

## 许可证

本项目采用 MIT 许可证。

## 致谢

感谢所有贡献者以及 OpenManus、LangGraph 等开源项目。