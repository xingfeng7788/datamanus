目前系统由以下智能体协同工作，采用langgraph react 多智能体模式：
![jiagoutu.drawio.png](jiagoutu.drawio.png)
1. **协调员（Coordinator）**：工作流程的入口点，处理初始交互并路由任务
2. **规划员（Planner）**：分析任务并制定执行策略
3. **项目经理（Supervisor）**：监督和管理其他智能体的执行
4. **研究员（Researcher）**：收集和分析信息
5. **程序员（Coder）**：负责代码生成和修改
6. **浏览器（Browser）**：整合 OpenManus 浏览器能力，执行高级网页浏览和信息检索
7. **汇报员（Reporter）**：生成工作流结果的报告和总结
8. **数据分析师（Data Analyst）**：专注于数据处理、清洗和分析任务

## 功能特性

### 核心能力
- 🤖 **多智能体生态**
    - **数据分析智能体**：内置专业数据分析能力
    - **OpenManus 浏览器**：集成强大的网页浏览和交互功能
    - **LLM 集成**：支持通义千问等开源模型，OpenAI 兼容接口，多层 LLM 系统适配

### 平台特性
- 👤 **用户系统**
    - 完整的用户注册与登录流程
    - 历史对话聊天记录保存与回溯

### 知识引擎
- 🧠 **Graphiti 集成**
    - **知识召回节点**：基于 Graphiti 的高效知识检索
    - **数据抽取节点**：智能从非结构化数据中抽取结构化知识

### 工具和集成
- 🔍 **搜索和检索**
    - 通过 Tavily API 进行网络搜索
    - 使用 Jina 进行神经搜索
    - 高级内容提取

### 开发特性
- 🐍 **Python 集成**
    - 内置 Python REPL
    - 代码执行环境
    - 使用 uv 进行包管理

### 工作流管理
- 📊 **可视化和控制**
    - 工作流程图可视化
    - 多智能体编排
    - 任务分配和监控

## 未来规划 (Roadmap)

- [ ] **多模态文件处理**：支持文件和图片上传
- [ ] **深度数据分析**：针对上传文件的数据挖掘与分析
- [ ] **视觉智能**：图片内容理解与分析
- [ ] **生成式 AI**：文生图 (Text-to-Image) 与图生图 (Image-to-Image) 能力集成

功能细节：
1. Coder采用沙箱执行模式 支持daytona 目前使用的Python REPL 支撑高级数据分析以及python代码生成的模式
2. Browser 采用openmanus智能体实现
3. 知识召回采用graphiti进行知识召回和构建。技术实现：混合检索的模式 向量检索 BM25 以及图谱检索
4. 数据分析师 有多个工具组成execute_sql_tool, list_tables_tool, get_schema_tool, create_plot_tool, retrieve_knowledge_tool
5. Researcher crawl_tool支持JIna以及firecrawl 、联网搜索实现tavily_tool

