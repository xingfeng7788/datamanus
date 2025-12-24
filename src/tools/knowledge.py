import logging
import os
from typing import Annotated
from langchain_core.tools import tool
from .decorators import log_io
from src.config import (
    VECTOR_DB_URL,
    VECTOR_DB_API_KEY,
    GRAPH_DB_URL,
    GRAPH_DB_USER,
    GRAPH_DB_PASSWORD,
)

logger = logging.getLogger(__name__)

# Initialize clients lazily or handle connection errors gracefully
def get_qdrant_client():
    try:
        from qdrant_client import QdrantClient
        return QdrantClient(url=VECTOR_DB_URL, api_key=VECTOR_DB_API_KEY)
    except ImportError:
        logger.error("qdrant-client not installed.")
        return None
    except Exception as e:
        logger.error(f"Failed to initialize Qdrant client: {e}")
        return None

def get_neo4j_driver():
    try:
        from neo4j import GraphDatabase
        return GraphDatabase.driver(GRAPH_DB_URL, auth=(GRAPH_DB_USER, GRAPH_DB_PASSWORD))
    except ImportError:
        logger.error("neo4j not installed.")
        return None
    except Exception as e:
        logger.error(f"Failed to initialize Neo4j driver: {e}")
        return None

@tool
@log_io
def retrieve_knowledge_tool(
    query: Annotated[str, "The query string to retrieve knowledge for."]
):
    """
    Retrieve knowledge from Vector Database (semantic search) and Graph Database (relationship search).
    Useful for finding business domain knowledge, definitions, or related entities.
    """
    results = []
    
    # Vector DB Search
    q_client = get_qdrant_client()
    if q_client:
        try:
            from src.agents.llm import get_embeddings
            embeddings = get_embeddings()
            vector = embeddings.embed_query(query)
            
            # Assuming a collection name 'knowledge_base'
            search_result = q_client.search(
                collection_name="knowledge_base",
                query_vector=vector,
                limit=3
            )
            
            vector_data = [hit.payload.get("text", str(hit.payload)) for hit in search_result]
            results.append(f"Vector DB Search: {vector_data}")
        except Exception as e:
            logger.error(f"Vector DB Search failed: {e}")
            results.append(f"Vector DB Search Error: {e}")
    else:
        results.append("Vector DB Client not available.")

    # Graph DB Search
    n_driver = get_neo4j_driver()
    if n_driver:
        try:
            with n_driver.session() as session:
                # A simple keyword match query or similar
                cypher_query = """
                MATCH (n)
                WHERE n.name CONTAINS $query OR n.description CONTAINS $query
                RETURN n.name AS name, n.description AS description, labels(n) AS labels
                LIMIT 5
                """
                graph_result = session.run(cypher_query, query=query)
                graph_data = [record.data() for record in graph_result]
                results.append(f"Graph DB Search: {graph_data}")
        except Exception as e:
            logger.error(f"Graph DB Search failed: {e}")
            results.append(f"Graph DB Search Error: {e}")
        finally:
            n_driver.close()
    else:
        results.append("Graph DB Driver not available.")

    return "\n\n".join(results)
