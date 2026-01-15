import os
import re
from datetime import datetime

from langchain_core.prompts import PromptTemplate
from langgraph.prebuilt.chat_agent_executor import AgentState


def get_prompt_template(prompt_name: str) -> str:
    template = open(os.path.join(os.path.dirname(__file__), f"{prompt_name}.md")).read()
    # Escape curly braces using backslash
    template = template.replace("{", "{{").replace("}", "}}")
    # Replace `<<VAR>>` with `{VAR}`
    template = re.sub(r"<<([^>>]+)>>", r"{\1}", template)
    return template


def apply_prompt_template(prompt_name: str, state: AgentState) -> list:
    system_prompt = PromptTemplate(
        input_variables=["CURRENT_TIME"],
        template=get_prompt_template(prompt_name),
    ).format(CURRENT_TIME=datetime.now().strftime("%a %b %d %Y %H:%M:%S %z"), **state)
    
    # Inject User Profile & Memory if available
    user_context = ""
    if state.get("user_profile"):
        profile = state["user_profile"]
        if profile:
            tags = profile.get("tags", [])
            summary = profile.get("summary", "")
            user_context += f"\n\n# User Context\nUser Tags: {', '.join(tags) if tags else 'None'}\nUser Persona: {summary}\n"
        
    if state.get("relevant_memories"):
        user_context += f"\n\n# Relevant Memories\n{state['relevant_memories']}\n"
        
    if user_context:
        user_context += "\nPlease adapt your response style and content based on the User Context and Memories above."
        
    return [{"role": "system", "content": system_prompt + user_context}] + state["messages"]
