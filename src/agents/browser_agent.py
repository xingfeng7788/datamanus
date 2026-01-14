from typing import List, Optional, Any, Sequence
from pydantic import Field, PrivateAttr

from langchain_openai import ChatOpenAI
from langchain_core.tools import BaseTool
from langchain_core.messages import HumanMessage, BaseMessage
from langgraph.prebuilt import create_react_agent
from langgraph.graph.graph import CompiledGraph

from libs.app.agent.base import BaseAgent
from libs.app.config import config
# from libs.app.tool.python_execute import PythonExecute
from libs.app.tool.browser_use_tool import BrowserUseTool
# from libs.app.tool.str_replace_editor import StrReplaceEditor
# from libs.app.tool.ask_human import AskHuman
# from libs.app.tool.terminate import Terminate
# from libs.app.tool.tool_collection import ToolCollection
from libs.app.logger import logger
from src.tools.langchain_adapter import wrap_openmanus_tool


class BrowserAgent(BaseAgent):
    """
    A browser agent that uses the browser_use library to control a browser.

    This agent can navigate web pages, interact with elements, fill forms,
    extract content, and perform other browser-based actions to accomplish tasks.
    """

    name: str = "browser"
    description: str = "A browser agent that can control a browser to accomplish tasks"
    # We use PrivateAttr to store things that are not Pydantic fields
    _graph: CompiledGraph = PrivateAttr()
    _tools: List[BaseTool] = PrivateAttr()
    _model: ChatOpenAI = PrivateAttr()

    def __init__(self, **data):
        super().__init__(**data)
        self._initialize_graph()

    def _initialize_graph(self):
        """Initialize the LangGraph agent."""
        # 1. Setup Tools
        # We wrap OpenManus tools
        openmanus_tools = [
            BrowserUseTool(),
        ]

        self._tools = [wrap_openmanus_tool(t) for t in openmanus_tools]

        # 2. Setup Model
        # Use default LLM config
        llm_config = config.llm.get("default", {})
        # If it's a dict (from config.llm dict), we use it directly
        # LLMSettings in config.py is a Pydantic model, but config.llm returns Dict[str, LLMSettings]
        # Wait, config.llm is Dict[str, LLMSettings].
        # Let's check config.py usage in llm.py

        # In llm.py: llm_config = llm_config.get(config_name, llm_config["default"])
        # So we can access fields directly

        default_config = config.llm.get("default")

        self._model = ChatOpenAI(
            model=default_config.model,
            api_key=default_config.api_key,
            base_url=default_config.base_url,
            temperature=default_config.temperature,
            max_tokens=default_config.max_tokens,
        )

        # 3. Create Agent
        self._graph = create_react_agent(self._model, self._tools)
        logger.info(f"Initialized LangGraph agent with {len(self._tools)} tools")

    async def step(self) -> str:
        """
        BaseAgent requires step(), but LangGraph manages the loop.
        We will override run() instead, so this might not be called if we implement run().
        But to be safe and compatible with BaseAgent structure:
        """
        raise NotImplementedError("LangGraphAgent manages its own loop in run()")

    async def cleanup(self):
        """Clean up resources used by the agent's tools."""
        logger.info(f"🧹 Cleaning up resources for agent '{self.name}'...")
        for tool_wrapper in self._tools:
            if hasattr(tool_wrapper, "openmanus_tool"):
                tool = tool_wrapper.openmanus_tool
                if hasattr(tool, "cleanup") and callable(tool.cleanup):
                    try:
                        logger.debug(f"🧼 Cleaning up tool: {tool.name}")
                        await tool.cleanup()
                    except Exception as e:
                        logger.error(f"🚨 Error cleaning up tool '{tool.name}': {e}", exc_info=True)
        logger.info(f"✨ Cleanup complete for agent '{self.name}'.")

    async def run(self, instruction: Optional[str] = None) -> str:
        """Execute the agent using LangGraph."""
        if not instruction:
            return "No request provided"

        logger.info(f"LangGraphAgent starting with request: {instruction}")

        inputs = {"messages": [HumanMessage(content=instruction)]}

        final_state = await self._graph.ainvoke(inputs)

        messages: List[BaseMessage] = final_state.get("messages", [])
        if not messages:
            return "No response from agent"

        # Get the last message
        last_msg = messages[-1]

        # Log the conversation history for debugging
        for msg in messages:
            logger.debug(f"[{msg.type}] {msg.content}")

        return last_msg.content

