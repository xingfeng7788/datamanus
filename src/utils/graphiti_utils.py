import logging
import asyncio
import traceback

from openai import AsyncOpenAI
from libs.graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
from libs.graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient

from src.config.env import (
    GRAPH_DB_URL,
    GRAPH_DB_USER,
    GRAPH_DB_PASSWORD,
)
from src.service.model_factory import model_factory
from src.models.model_config import ModelType

logger = logging.getLogger(__name__)

try:
    from libs.graphiti_core import Graphiti
    from libs.graphiti_core.embedder import OpenAIEmbedderConfig, OpenAIEmbedder
    from libs.graphiti_core.llm_client import LLMConfig
    from libs.graphiti_core.driver.neo4j_driver import Neo4jDriver
except ImportError:
    logger.warning("graphiti-core not installed.")
    Graphiti = None

def get_graphiti_client(database_name: str = "neo4j"):
    """
    Initialize and return a Graphiti client instance.
    """
    if Graphiti is None:
        logger.error("graphiti-core is not installed.")
        return None

    if not GRAPH_DB_URL or not GRAPH_DB_USER or not GRAPH_DB_PASSWORD:
        logger.error("Graph DB credentials not configured.")
        return None
    try:
        # 从model_factory获取配置
        llm_config_data = model_factory.get_llm_config(ModelType.LLM)
        embedding_config_data = model_factory.get_embedding_config()
        rerank_config_data = model_factory.get_rerank_config()
        
        # Configure Graphiti
        llm_config = LLMConfig(
            api_key=llm_config_data.get("api_key"),
            base_url=llm_config_data.get("base_url"),
            model=llm_config_data.get("model"),
        )
        llm_client = OpenAIGenericClient(config=llm_config, max_tokens=8192)

        # Initialize AsyncOpenAI client
        openai_client = AsyncOpenAI(
            api_key=llm_config_data.get("api_key"),
            base_url=llm_config_data.get("base_url"),
            max_retries=10,
        )

        embedding_llm_config = OpenAIEmbedderConfig(
            api_key=embedding_config_data.get("api_key"),
            base_url=embedding_config_data.get("base_url"),
            embedding_model=embedding_config_data.get("model")
        )
        embedding_llm = OpenAIEmbedder(config=embedding_llm_config, client=openai_client)

        rerank_llm_config = LLMConfig(
            api_key=rerank_config_data.get("api_key"),
            base_url=rerank_config_data.get("base_url"),
            model=rerank_config_data.get("model") or "gte_rerank",
        )
        rerank_client = OpenAIRerankerClient(
            config=rerank_llm_config
        )

        driver = Neo4jDriver(
            uri=GRAPH_DB_URL,
            user=GRAPH_DB_USER,
            password=GRAPH_DB_PASSWORD,
            database=database_name
        )

        graphiti = Graphiti(
            graph_driver=driver,
            llm_client=llm_client,
            embedder=embedding_llm,
            cross_encoder=rerank_client,
        )

        return graphiti
    except Exception as e:
        logger.error(f"Graphiti client initialization failed: {e}")
        logger.error(traceback.format_exc())
        return None


def get_memory_graphiti_client():
    """
    Returns a Graphiti client connected to the 'memory' database.
    """
    return get_graphiti_client(database_name="memory")
