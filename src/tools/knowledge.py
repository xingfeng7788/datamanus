import logging
import os
import asyncio
from typing import Annotated
from langchain_core.tools import tool
from .decorators import log_io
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
    from libs.graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient
    from libs.graphiti_core.llm_client import LLMConfig
    from libs.graphiti_core.search.search_config_recipes import NODE_HYBRID_SEARCH_RRF
    from libs.graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
    from openai import AsyncOpenAI
except ImportError:
    logger.warning("graphiti-core not installed. Knowledge retrieval will be limited.")
    Graphiti = None

@tool
@log_io
async def retrieve_knowledge_tool(
    query: Annotated[str, "The query string to retrieve knowledge for."]
):
    """
    Retrieve knowledge from the Knowledge Graph using Graphiti.
    Useful for finding business domain knowledge, definitions, or related entities.
    """
    if Graphiti is None:
        return "Error: graphiti-core is not installed."
    
    if not GRAPH_DB_URL or not GRAPH_DB_USER or not GRAPH_DB_PASSWORD:
        return "Error: Graph DB credentials not configured."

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
    llm_client = OpenAIGenericClient(config=llm_config)

    # 初始化 AsyncOpenAI 客户端并增加嵌入max_retries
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
        model=rerank_config_data.get("model"),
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

    results_text = []

    try:
        # 1. 执行结合语义相似性和 BM25 检索的混合搜索 默认返回top10
        """
        对知识图谱进行混合搜索。
        该方法对图执行搜索查询，将向量和
        基于文本的搜索技术用于检索相关事实，并将边缘返回字符串。
        """
        results = await graphiti.search(query)
        if not results:
            results_text.append("No results found.")
        else:
            results_text.append(f"### 执行结合语义相似性和 BM25 检索的混合搜索: '{query}':")
            for i, result in enumerate(results):
                results_text.append(f"{i+1}. {result.fact}")

        # 2. 使用排名靠前的搜索结果的UUID作为重排的中心节点
        if results and len(results) > 0:
            center_node_uuid = results[0].source_node_uuid
            reranked_results = await graphiti.search(
                query, center_node_uuid=center_node_uuid
            )
            
            if reranked_results:
                results_text.append(f"\n###  重新排序的结果（中心节点）: {center_node_uuid}):")
                for i, result in enumerate(reranked_results):
                    results_text.append(f"{i+1}. {result.fact}")

        # 3. 使用节点搜索
        """
        search_（替换_search）是我们的高级搜索方法，返回图对象（节点和边）
        而不是一堆事实。该终端允许终端用户使用更高级的功能，如过滤器和
        图中不同层的搜索和重新排序方法不同。
        """
        node_search_config = NODE_HYBRID_SEARCH_RRF.model_copy(deep=True)
        node_search_config.limit = 5
        
        node_search_results = await graphiti.search_(
            query=query,
            config=node_search_config,
        )

        if node_search_results.nodes:
            results_text.append(f"\n### 图对象计算结果:")
            for node in node_search_results.nodes:
                node_summary = node.summary[:200] + '...' if len(node.summary) > 200 else node.summary
                results_text.append(f"- Name: {node.name}")
                results_text.append(f"  Summary: {node_summary}")
                results_text.append(f"  Labels: {', '.join(node.labels)}")
                results_text.append(f"  DbName: {node.group_id}")

        return "\n".join(results_text)

    except Exception as e:
        logger.error(f"Graphiti search failed: {e}", exc_info=True)
        return f"Error retrieving knowledge: {e}"
    finally:
        await graphiti.close()
