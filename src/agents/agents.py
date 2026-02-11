from langgraph.prebuilt import create_react_agent

from src.prompts import apply_prompt_template
from src.tools import (
    bash_tool,
    browser_tool,
    crawl_tool,
    python_repl_tool,
    tavily_tool,
    execute_sql_tool,
    list_tables_tool,
    get_schema_tool,
    list_databases_tool,
    create_plot_tool,
    retrieve_knowledge_tool,
    text_to_image_tool,
    image_to_image_tool,
    image_understanding_tool,
    text_to_video_tool,
    image_to_video_tool,
    reference_to_video_tool,
    inspect_file,
    export_sql_to_csv_tool,
)

from .llm import get_llm_by_type
from src.config.agents import AGENT_LLM_MAP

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


browser_agent = create_react_agent(
    get_llm_by_type(AGENT_LLM_MAP["browser"]),
    tools=[browser_tool],
    prompt=lambda state: apply_prompt_template("browser", state),
)


data_analyst_agent = create_react_agent(
    get_llm_by_type(AGENT_LLM_MAP["data_analyst"]),
    tools=[execute_sql_tool, list_tables_tool, get_schema_tool, list_databases_tool, create_plot_tool, retrieve_knowledge_tool, export_sql_to_csv_tool],
    prompt=lambda state: apply_prompt_template("data_analyst", state),
)


file_analyst_agent = create_react_agent(
    get_llm_by_type(AGENT_LLM_MAP["file_analyst"]),
    tools=[inspect_file, python_repl_tool, create_plot_tool],
    prompt=lambda state: apply_prompt_template("file_analyst", state),
)


vision_agent = create_react_agent(
    get_llm_by_type(AGENT_LLM_MAP["base"]),
    tools=[
        text_to_image_tool,
        image_to_image_tool,
        image_understanding_tool,
        text_to_video_tool,
        image_to_video_tool,
        reference_to_video_tool,
    ],
    prompt=lambda state: apply_prompt_template("vision", state),
)
