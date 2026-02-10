from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from typing import Optional

from src.service.model_factory import model_factory
from src.models.model_config import ModelType
from src.config.agents import LLMType


def create_openai_llm(
    model: str,
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    temperature: float = 0.0,
    **kwargs,
) -> ChatOpenAI:
    """
    Create a ChatOpenAI instance with the specified configuration
    """
    # Only include base_url in the arguments if it's not None or empty
    llm_kwargs = {"model": model, "temperature": temperature, **kwargs}

    if base_url:  # This will handle None or empty string
        llm_kwargs["base_url"] = base_url

    if api_key:  # This will handle None or empty string
        llm_kwargs["api_key"] = api_key

    return ChatOpenAI(**llm_kwargs)


# Cache for LLM instances
_llm_cache: dict[LLMType, ChatOpenAI] = {}


def get_llm_by_type(llm_type: LLMType) -> ChatOpenAI:
    """
    Get LLM instance by type. Returns cached instance if available.
    Uses model_factory to get configuration from database.
    """
    if llm_type in _llm_cache:
        return _llm_cache[llm_type]

    if llm_type == "reasoning":
        config = model_factory.get_llm_config(ModelType.REASONING)
    elif llm_type == "basic":
        config = model_factory.get_llm_config(ModelType.LLM)
    elif llm_type == "vision":
        config = model_factory.get_llm_config(ModelType.VL)
    else:
        raise ValueError(f"Unknown LLM type: {llm_type}")

    llm = create_openai_llm(
        model=config["model"],
        base_url=config.get("base_url"),
        api_key=config.get("api_key"),
        temperature=config.get("temperature", 0.0),
    )

    _llm_cache[llm_type] = llm
    return llm


def clear_llm_cache():
    """Clear the LLM cache to force re-initialization with new configs"""
    global _llm_cache
    _llm_cache.clear()
    model_factory.clear_cache()


# Initialize LLMs for different purposes - now these will be cached
reasoning_llm = get_llm_by_type("reasoning")
basic_llm = get_llm_by_type("basic")
vl_llm = get_llm_by_type("vision")


if __name__ == "__main__":
    stream = reasoning_llm.stream("what is mcp?")
    full_response = ""
    for chunk in stream:
        full_response += chunk.content
    print(full_response)

    basic_llm.invoke("Hello")
    vl_llm.invoke("Hello")
