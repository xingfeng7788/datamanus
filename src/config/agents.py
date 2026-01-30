from typing import Literal

# Define available LLM types
LLMType = Literal["basic", "reasoning", "vision"]

# Define agent-LLM mapping
AGENT_LLM_MAP: dict[str, LLMType] = {
    "base": "basic",
    "coordinator": "basic",  # 协调默认使用basic llm
    "planner": "reasoning",  # 计划默认使用basic llm
    "supervisor": "basic",  # 决策使用basic llm
    "researcher": "basic",  # 简单搜索任务使用basic llm
    "coder": "basic",  # 编程任务使用basic llm
    "browser": "basic",  # 浏览器操作使用vision llm
    "reporter": "basic",  # 编写报告使用basic llm
    "data_analyst": "basic",  # 数据分析使用basic llm
    "file_analyst": "basic",  # 文件分析使用basic llm
    "vision": "vision",  # 视觉任务使用vision llm
}
