import asyncio
import logging
from typing import Type

from pydantic import BaseModel, Field
from langchain.tools import BaseTool

from src.agents.browser_agent import BrowserAgent

logger = logging.getLogger(__name__)


# --- 2. 浏览器工具封装 ---
class BrowserUseInput(BaseModel):
    instruction: str = Field(..., description="需要浏览器执行的自然语言指令，支持网页搜索、数据提取和交互操作")


class BrowserTool(BaseTool):
    name: str = "browser"
    description: str = (
        "Use this tool to interact with web browsers. Input should be a natural language description of what you want to do with the browser, such as 'Go to google.com and search for browser-use', or 'Navigate to Reddit and find the top post about AI'."
    )
    args_schema: Type[BaseModel] = BrowserUseInput

    async def _arun(self, instruction: str) -> str:
        """异步执行浏览器任务，这是 LangGraph 调用的首选路径"""
        
        agent = BrowserAgent()

        try:
            logger.info(f"Starting browser task: {instruction}")
            
            # 使用 BrowserAgent 执行任务
            result = await agent.run(instruction=instruction)

            return str(result)
            
        except Exception as e:
            logger.error(f"Browser tool execution failed: {e}", exc_info=True)
            return f"浏览器工具执行出错: {str(e)}"
        finally:
            # 清理资源
            if agent:
                try:
                    await agent.cleanup()
                except Exception as e:
                    logger.error(f"Error cleaning up browser agent: {e}")

    def _run(self, instruction: str) -> str:
        """同步回退方法"""
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        return loop.run_until_complete(self._arun(instruction))


# 实例化工具
browser_tool = BrowserTool()