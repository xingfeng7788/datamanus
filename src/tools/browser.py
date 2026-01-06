import asyncio
import logging
import os
from datetime import datetime
from typing import Type

from browser_use.browser.browser import BrowserConfig
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from langchain.tools import BaseTool

from browser_use import Agent as BrowserAgent
from browser_use import Browser, AgentHistoryList

# 假设这些是从你的 src.config 导入的
from src.config import CHROME_INSTANCE_PATH
from src.config.env import BASIC_EMBEDDING_MODEL, BASIC_EMBEDDING_DIMS

logger = logging.getLogger(__name__)


# --- 2. 浏览器工具封装 ---
class BrowserUseInput(BaseModel):
    instruction: str = Field(..., description="需要浏览器执行的自然语言指令，支持网页搜索、数据提取和交互操作")


browser_config = BrowserConfig(
    headless=True,
    # chrome_instance_path=CHROME_INSTANCE_PATH,
)

class BrowserTool(BaseTool):
    name: str = "browser"
    description: str = (
        "Use this tool to interact with web browsers. Input should be a natural language description of what you want to do with the browser, such as 'Go to google.com and search for browser-use', or 'Navigate to Reddit and find the top post about AI'."
    )
    args_schema: Type[BaseModel] = BrowserUseInput

    async def _arun(self, instruction: str) -> str:
        """异步执行浏览器任务，这是 LangGraph 调用的首选路径"""
        # 每次任务创建一个新的 Browser 实例，确保 Session 隔离和 CDP 连接新鲜
        browser = Browser(browser_config)
        
        try:
            logger.info(f"Starting browser task: {instruction}")
            
            from src.agents.llm import vl_llm, basic_llm

            extend_system_message = """
                SKIP YOUTUBE ADS INSTRUCTIONS:
                - To skip a Youtube ad, click the Skip button
                - The Skip button is the button that says "Skip" and is usually located at the bottom of the video player
                - You can also click the Skip button to skip the ad
                PRIORITIZE gathering information before taking any action.
                If you have been stuck on the same page for too long, try a different approach.
            """
            agent = BrowserAgent(
                task=instruction,
                llm=vl_llm,
                browser=browser,
            )

            result = await agent.run()

            return (
                str(result)
                if not isinstance(result, AgentHistoryList)
                else result.final_result
            )
            
        except Exception as e:
            logger.error(f"Browser tool execution failed: {e}", exc_info=True)
            return f"浏览器工具执行出错: {str(e)}"
        finally:
            # --- 优化4: 安全清理 ---
            if browser:
                try:
                    await browser.close()
                except Exception as e:
                    logger.error(f"Error closing browser instance: {e}")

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