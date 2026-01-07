from typing import List, Optional
from pydantic import PrivateAttr

from langchain_openai import ChatOpenAI
from langchain_core.tools import BaseTool
from langgraph.prebuilt import create_react_agent
from langgraph.graph.graph import CompiledGraph

from app.agent.base import BaseAgent
from app.config import config
from app.tool.browser_use_tool import BrowserUseTool
from app.logger import logger
from src.tools.langchain_adapter import wrap_openmanus_tool
from src.prompts import apply_prompt_template


class BrowserAgent(BaseAgent):
    """
    A browser agent that uses the browser_use library to control a browser.

    This agent can navigate web pages, interact with elements, fill forms,
    extract content, and perform other browser-based actions to accomplish tasks.
    It returns a CompiledGraph to be fully compatible with create_react_agent usage patterns.
    """

    name: str = "browser"
    description: str = "A browser agent that can control a browser to accomplish tasks"
    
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
        default_config = config.llm.get("default")
        
        self._model = ChatOpenAI(
            model=default_config.model,
            api_key=default_config.api_key,
            base_url=default_config.base_url,
            temperature=default_config.temperature,
            max_tokens=default_config.max_tokens,
        )

        # 3. Create Agent
        # Pass the system prompt function if needed, or just create standard react agent
        self._graph = create_react_agent(
            self._model, 
            self._tools,
            prompt=lambda state: apply_prompt_template("browser", state)
        )
        logger.info(f"Initialized LangGraph agent with {len(self._tools)} tools")

    async def step(self) -> str:
        raise NotImplementedError("LangGraphAgent manages its own loop via the graph")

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

    # To be compatible with create_react_agent return type (CompiledGraph),
    # we make this class act like one or provide access to it.
    # However, since this class inherits from BaseAgent (Pydantic model),
    # it cannot inherit from CompiledGraph directly.
    # The user asked to "return CompiledGraph agent". 
    # If the intention is to use this class INSTANCE as the agent in the graph,
    # we should expose the graph's invoke/ainvoke methods.
    
    async def ainvoke(self, input: dict, config: Optional[dict] = None, **kwargs):
        """Proxy ainvoke to the internal graph."""
        return await self._graph.ainvoke(input, config, **kwargs)

    def invoke(self, input: dict, config: Optional[dict] = None, **kwargs):
        """Proxy invoke to the internal graph."""
        return self._graph.invoke(input, config, **kwargs)
        
    @property
    def graph(self) -> CompiledGraph:
        """Access the underlying compiled graph."""
        return self._graph