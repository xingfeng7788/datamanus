import asyncio

from pydantic import BaseModel, Field
from typing import Optional, ClassVar, Type
from langchain.tools import BaseTool
from browser_use import AgentHistoryList, Browser
from browser_use import Agent as BrowserAgent
from src.tools.decorators import create_logged_tool
from src.config import CHROME_INSTANCE_PATH, VL_MODEL, VL_BASE_URL, VL_API_KEY

expected_browser = None

# Use Chrome instance if specified
if CHROME_INSTANCE_PATH:
    expected_browser = Browser(
        executable_path=CHROME_INSTANCE_PATH
    )


class BrowserUseInput(BaseModel):
    """Input for WriteFileTool."""

    instruction: str = Field(..., description="The instruction to use browser")


class BrowserTool(BaseTool):
    name: ClassVar[str] = "browser"
    args_schema: Type[BaseModel] = BrowserUseInput
    description: ClassVar[str] = (
        "Use this tool to interact with web browsers. Input should be a natural language description of what you want to do with the browser, such as 'Go to google.com and search for browser-use', or 'Navigate to Reddit and find the top post about AI'."
    )

    _agent: Optional[BrowserAgent] = None

    def _run(self, instruction: str) -> str:
        """Run the browser task synchronously."""
        # from src.agents.llm import vl_llm
        from browser_use.llm.openai.chat import ChatOpenAI
        vl_llm = ChatOpenAI(
            model=VL_MODEL,
            base_url=VL_BASE_URL,
            api_key=VL_API_KEY,
        )
        extend_system_message = """

        SKIP YOUTUBE ADS INSTRUCTIONS:
        - To skip a Youtube ad, click the Skip button
        - The Skip button is the button that says "Skip" and is usually located at the bottom of the video player
        - You can also click the Skip button to skip the ad
        PRIORITIZE gathering information before taking any action.
        If you have been stuck on the same page for too long, try a different approach.
        """

        self._agent = BrowserAgent(
            task=instruction,  # Will be set per request
            llm=vl_llm,
            browser=expected_browser,
            extend_system_message=extend_system_message,
        )
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                result = loop.run_until_complete(self._agent.run())
                return (
                    str(result)
                    if not isinstance(result, AgentHistoryList)
                    else result.final_result()
                )
            finally:
                loop.close()
        except Exception as e:
            return f"Error executing browser task: {str(e)}"

    async def _arun(self, instruction: str) -> str:
        """Run the browser task asynchronously."""
        from browser_use.llm.openai.chat import ChatOpenAI
        vl_llm = ChatOpenAI(
            model=VL_MODEL,
            base_url=VL_BASE_URL,
            api_key=VL_API_KEY,
        )
        extend_system_message = """

        SKIP YOUTUBE ADS INSTRUCTIONS:
        - To skip a Youtube ad, click the Skip button
        - The Skip button is the button that says "Skip" and is usually located at the bottom of the video player
        - You can also click the Skip button to skip the ad
        PRIORITIZE gathering information before taking any action.
        If you have been stuck on the same page for too long, try a different approach.
        """
        self._agent = BrowserAgent(
            task=instruction, llm=vl_llm, browser=expected_browser,  # Will be set per request,
            extend_system_message=extend_system_message
        )
        try:
            result = await self._agent.run()
            return (
                str(result)
                if not isinstance(result, AgentHistoryList)
                else result.final_result()
            )
        except Exception as e:
            return f"Error executing browser task: {str(e)}"


BrowserTool = create_logged_tool(BrowserTool)
browser_tool = BrowserTool()
