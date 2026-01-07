from langgraph.prebuilt import create_react_agent

# from app.tool import BrowserUseTool
from src.prompts import apply_prompt_template
from src.tools import (
    bash_tool,
    # browser_tool,
    crawl_tool,
    python_repl_tool,
    tavily_tool,
    execute_sql_tool,
    list_tables_tool,
    get_schema_tool,
    create_plot_tool,
    retrieve_knowledge_tool
)
from .browser_agent import BrowserAgent

from .llm import get_llm_by_type
from src.config.agents import AGENT_LLM_MAP
# from src.tools.langchain_adapter import wrap_openmanus_tool

# Create agents using configured LLM types
research_agent = create_react_agent(
    get_llm_by_type(AGENT_LLM_MAP["researcher"]),
    tools=[tavily_tool, crawl_tool],
    prompt=lambda state: apply_prompt_template("researcher", state),
)

coder_agent = create_react_agent(
    get_llm_by_type(AGENT_LLM_MAP["coder"]),
    tools=[python_repl_tool, bash_tool],
    prompt=lambda state: apply_prompt_template("coder", state),
)

from src.agents.browser_agent import BrowserAgent

# browser_agent = create_react_agent(
#     get_llm_by_type(AGENT_LLM_MAP["browser"]),
#     tools=[wrap_openmanus_tool(BrowserInstructionTool())],
#     prompt=lambda state: apply_prompt_template("browser", state),
# )

# Initialize the custom BrowserAgent which encapsulates the graph
browser_agent = BrowserAgent()


data_analyst_agent = create_react_agent(
    get_llm_by_type(AGENT_LLM_MAP["data_analyst"]),
    tools=[execute_sql_tool, list_tables_tool, get_schema_tool, create_plot_tool, retrieve_knowledge_tool],
    prompt=lambda state: apply_prompt_template("data_analyst", state),
)
