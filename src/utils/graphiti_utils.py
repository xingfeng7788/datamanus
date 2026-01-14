import logging
import asyncio
from openai import AsyncOpenAI
from libs.graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
from libs.graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient

from src.config.env import (
    GRAPH_DB_URL,
    GRAPH_DB_USER,
    GRAPH_DB_PASSWORD,
    BASIC_API_KEY,
    BASIC_BASE_URL,
    BASIC_MODEL,
    BASIC_EMBEDDING_MODEL,
    BASIC_RERRANK_MODEL
)

logger = logging.getLogger(__name__)

try:
    from libs.graphiti_core import Graphiti
    from libs.graphiti_core.embedder import OpenAIEmbedderConfig, OpenAIEmbedder
    from libs.graphiti_core.llm_client import LLMConfig
except ImportError:
    logger.warning("graphiti-core not installed.")
    Graphiti = None

def get_graphiti_client():
    """
    Initialize and return a Graphiti client instance.
    """
    if Graphiti is None:
        logger.error("graphiti-core is not installed.")
        return None

    if not GRAPH_DB_URL or not GRAPH_DB_USER or not GRAPH_DB_PASSWORD:
        logger.error("Graph DB credentials not configured.")
        return None

    # Configure Graphiti
    llm_config = LLMConfig(
        api_key=BASIC_API_KEY,
        base_url=BASIC_BASE_URL,
        model=BASIC_MODEL,
    )
    llm_client = OpenAIGenericClient(config=llm_config, max_tokens=8192)

    # Initialize AsyncOpenAI client
    openai_client = AsyncOpenAI(
        api_key=BASIC_API_KEY,
        base_url=BASIC_BASE_URL,
        max_retries=10,
    )

    embedding_llm_config = OpenAIEmbedderConfig(
        api_key=BASIC_API_KEY,
        base_url=BASIC_BASE_URL,
        embedding_model=BASIC_EMBEDDING_MODEL
    )
    embedding_llm = OpenAIEmbedder(config=embedding_llm_config, client=openai_client)
    
    rerank_llm_config = LLMConfig(
        api_key=BASIC_API_KEY,
        base_url=BASIC_BASE_URL,
        model=BASIC_RERRANK_MODEL or "gte_rerank",
    )
    rerank_client = OpenAIRerankerClient(
        config=rerank_llm_config
    )
    
    graphiti = Graphiti(
        GRAPH_DB_URL, 
        GRAPH_DB_USER, 
        GRAPH_DB_PASSWORD, 
        llm_client=llm_client, 
        embedder=embedding_llm,
        cross_encoder=rerank_client,
    )
    
    return graphiti
