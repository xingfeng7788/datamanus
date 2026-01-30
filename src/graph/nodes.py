import logging
import json
from copy import deepcopy
from typing import Literal
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables.config import (
    RunnableConfig)
from langgraph.types import Command
from langgraph.graph import END

from src.agents import research_agent, coder_agent, browser_agent, data_analyst_agent, vision_agent, file_analyst_agent
from src.agents.llm import get_llm_by_type
from src.config import TEAM_MEMBERS
from src.config.agents import AGENT_LLM_MAP
from src.prompts.template import apply_prompt_template
from src.tools.search import tavily_tool
from src.tools.knowledge import retrieve_knowledge_tool
from .types import State, Router
from ..config.env import LANGGRAPH_RECURSION_LIMIT

logger = logging.getLogger(__name__)

RESPONSE_FORMAT = "来自 {} 的回复：\n\n<response>\n{}\n</response>\n\n*请执行下一步。*"


async def knowledge_node(state: State) -> Command[Literal["planner"]]:
    """Node for retrieving knowledge from Vector and Graph DBs before planning."""
    if state['search_before_planning']:
        return Command(
            goto="planner",
        )
    logger.info("Knowledge Retrieval node starting")
    
    # Extract the original user query (assuming it's the first message or the last user message)
    # We'll use the last message content which is typically the user's request in this flow
    user_query = state["messages"][-1].content
    
    # Handle multimodal content (list of items)
    if isinstance(user_query, list):
        # Extract text parts only
        text_parts = [item["text"] for item in user_query if item.get("type") == "text"]
        user_query = " ".join(text_parts)
    
    knowledge_result = await retrieve_knowledge_tool.ainvoke(user_query)
    
    logger.info("Knowledge retrieved")
    logger.debug(f"Knowledge content: {knowledge_result}")

    # Construct a message to pass this knowledge to the planner
    # We format it nicely so the planner understands this is internal context
    context_content = ""
    if knowledge_result:
        context_content = f"## Internal Knowledge Retrieval Results\n\nThe following information was retrieved from the internal knowledge base (Vector DB & Graph DB) regarding the user's request:\n\n{knowledge_result}\n\nPlease utilize this information when creating the plan."
    return Command(
        update={
            "messages": [
                HumanMessage(
                    content=context_content,
                    name="knowledge_system",
                )
            ]
        },
        goto="planner",
    )


def research_node(state: State) -> Command[Literal["supervisor"]]:
    """Node for the researcher agent that performs research tasks."""
    logger.info("Research agent starting task")
    result = research_agent.invoke(state)
    logger.info("Research agent completed task")
    logger.debug(f"Research agent response: {result['messages'][-1].content}")
    return Command(
        update={
            "messages": [
                HumanMessage(
                    content=RESPONSE_FORMAT.format(
                        "researcher", result["messages"][-1].content
                    ),
                    name="researcher",
                )
            ]
        },
        goto="supervisor",
    )


def code_node(state: State) -> Command[Literal["supervisor"]]:
    """Node for the coder agent that executes Python code."""
    logger.info("Code agent starting task")
    config = RunnableConfig(
        recursion_limit=LANGGRAPH_RECURSION_LIMIT
    )
    result = coder_agent.invoke(state, config=config)
    logger.info("Code agent completed task")
    logger.debug(f"Code agent response: {result['messages'][-1].content}")
    return Command(
        update={
            "messages": [
                HumanMessage(
                    content=RESPONSE_FORMAT.format(
                        "coder", result["messages"][-1].content
                    ),
                    name="coder",
                )
            ]
        },
        goto="supervisor",
    )


# def browser_node(state: State) -> Command[Literal["supervisor"]]:
#     """Node for the browser agent that performs web browsing tasks."""
#     logger.info("Browser agent starting task")
#     result = browser_agent.invoke(state)
#     logger.info("Browser agent completed task")
#     logger.debug(f"Browser agent response: {result['messages'][-1].content}")
#     return Command(
#         update={
#             "messages": [
#                 HumanMessage(
#                     content=RESPONSE_FORMAT.format(
#                         "browser", result["messages"][-1].content
#                     ),
#                     name="browser",
#                 )
#             ]
#         },
#         goto="supervisor",
#     )

# --- 4. LangGraph Node 定义 ---
async def browser_node(state: State) -> Command[Literal["supervisor"]]:
    """Browser 代理节点"""
    logging.info("Browser agent starting task")
    config = RunnableConfig(
        recursion_limit=LANGGRAPH_RECURSION_LIMIT
    )
    # 关键：使用 ainvoke (异步调用)
    result = await browser_agent.ainvoke(state, config)

    logging.info("Browser agent completed task")

    # 提取最后一条消息内容
    last_msg_content = result["messages"][-1].content

    return Command(
        update={
            "messages": [
                HumanMessage(
                    content=f"[Browser Result]\n{last_msg_content}",
                    name="browser",
                )
            ]
        },
        goto="supervisor",
    )

def data_analyst_node(state: State) -> Command[Literal["supervisor"]]:
    """Node for the data analyst agent that performs SQL and visualization tasks."""
    logger.info("Data Analyst agent starting task")
    config = RunnableConfig(
        recursion_limit=LANGGRAPH_RECURSION_LIMIT
    )
    result = data_analyst_agent.invoke(state, config=config)
    logger.info("Data Analyst agent completed task")
    logger.debug(f"Data Analyst agent response: {result['messages'][-1].content}")
    return Command(
        update={
            "messages": [
                HumanMessage(
                    content=RESPONSE_FORMAT.format(
                        "data_analyst", result["messages"][-1].content
                    ),
                    name="data_analyst",
                )
            ]
        },
        goto="supervisor",
    )


def file_analyst_node(state: State) -> Command[Literal["supervisor"]]:
    """Node for the file analyst agent that performs local file analysis tasks."""
    logger.info("File Analyst agent starting task")
    config = RunnableConfig(
        recursion_limit=LANGGRAPH_RECURSION_LIMIT
    )
    result = file_analyst_agent.invoke(state, config=config)
    logger.info("File Analyst agent completed task")
    logger.debug(f"File Analyst agent response: {result['messages'][-1].content}")
    return Command(
        update={
            "messages": [
                HumanMessage(
                    content=RESPONSE_FORMAT.format(
                        "file_analyst", result["messages"][-1].content
                    ),
                    name="file_analyst",
                )
            ]
        },
        goto="supervisor",
    )


def vision_node(state: State) -> Command[Literal["supervisor"]]:
    """Node for the vision agent that performs visual tasks."""
    logger.info("Vision agent starting task")
    # config = RunnableConfig(
    #     recursion_limit=LANGGRAPH_RECURSION_LIMIT
    # )
    result = vision_agent.invoke(state)
    logger.info("Vision agent completed task")
    logger.debug(f"Vision agent response: {result['messages'][-1].content}")
    return Command(
        update={
            "messages": [
                HumanMessage(
                    content=RESPONSE_FORMAT.format(
                        "vision", result["messages"][-1].content
                    ),
                    name="vision",
                )
            ]
        },
        goto="supervisor",
    )


def supervisor_node(state: State) -> Command[Literal[*TEAM_MEMBERS, "__end__"]]:
    """Supervisor node that decides which agent should act next."""
    logger.info("Supervisor evaluating next action")
    messages = apply_prompt_template("supervisor", state)
    response = (
        get_llm_by_type(AGENT_LLM_MAP["supervisor"])
        .with_structured_output(Router)
        .invoke(messages)
    )
    goto = response["next"]
    logger.debug(f"Current state messages: {state['messages']}")
    logger.debug(f"Supervisor response: {response}")

    if goto == "FINISH":
        goto = "__end__"
        logger.info("Workflow completed")
    else:
        logger.info(f"Supervisor delegating to: {goto}")

    return Command(goto=goto, update={"next": goto})


def planner_node(state: State) -> Command[Literal["supervisor", "__end__"]]:
    """Planner node that generate the full plan."""
    logger.info("Planner generating full plan")
    messages = apply_prompt_template("planner", state)
    # whether to enable deep thinking mode
    llm = get_llm_by_type("basic")
    if state.get("deep_thinking_mode"):
        llm = get_llm_by_type("reasoning")
    if state.get("search_before_planning"):
        searched_content = tavily_tool.invoke({"query": state["messages"][-1].content})
        messages = deepcopy(messages)
        messages[
            -1
        ].content += f"\n\n# Relative Search Results\n\n{json.dumps([{'titile': elem['title'], 'content': elem['content']} for elem in searched_content], ensure_ascii=False)}"
    stream = llm.stream(messages)
    full_response = ""
    for chunk in stream:
        full_response += chunk.content
    logger.debug(f"Current state messages: {state['messages']}")
    logger.debug(f"Planner response: {full_response}")

    if full_response.startswith("```json"):
        full_response = full_response.removeprefix("```json")

    if full_response.endswith("```"):
        full_response = full_response.removesuffix("```")

    goto = "supervisor"
    try:
        json.loads(full_response)
    except json.JSONDecodeError:
        logger.warning("Planner response is not a valid JSON")
        goto = "__end__"

    return Command(
        update={
            "messages": [HumanMessage(content=full_response, name="planner")],
            "full_plan": full_response,
        },
        goto=goto,
    )


def coordinator_node(state: State) -> Command[Literal["knowledge", "planner", "__end__"]]:
    """Coordinator node that communicate with customers."""
    logger.info("Coordinator talking.")
    messages = apply_prompt_template("coordinator", state)
    response = get_llm_by_type(AGENT_LLM_MAP["coordinator"]).invoke(messages)
    logger.debug(f"Current state messages: {state['messages']}")
    logger.debug(f"reporter response: {response}")

    goto = "__end__"
    if "handoff_to_planner_skip_knowledge" in response.content:
        goto = "planner"
        return Command(
            goto=goto,
        )
    elif "handoff_to_planner" in response.content:
        goto = "knowledge"
        return Command(
            goto=goto,
        )

    return Command(
        update={
            "messages": [
                AIMessage(
                    content=response.content,
                    name="coordinator",
                )
            ]
        },
        goto=goto,
    )


def reporter_node(state: State) -> Command[Literal["supervisor"]]:
    """Reporter node that write a final report."""
    logger.info("Reporter write final report")
    messages = apply_prompt_template("reporter", state)
    response = get_llm_by_type(AGENT_LLM_MAP["reporter"]).invoke(messages)
    logger.debug(f"Current state messages: {state['messages']}")
    logger.debug(f"reporter response: {response}")

    return Command(
        update={
            "messages": [
                HumanMessage(
                    content=RESPONSE_FORMAT.format("reporter", response.content),
                    name="reporter",
                )
            ]
        },
        goto="supervisor",
    )
