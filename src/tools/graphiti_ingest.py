import logging
import json
import os
import asyncio
from datetime import datetime, timezone
from typing import Annotated

from openai import AsyncOpenAI
from graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
from langchain_core.tools import tool
from sqlalchemy import inspect

from graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient
from src.config.env import (
    GRAPH_DB_URL,
    GRAPH_DB_USER,
    GRAPH_DB_PASSWORD,
    BASIC_API_KEY,
    BASIC_BASE_URL,
    MYSQL_DATABASE, BASIC_MODEL, BASIC_EMBEDDING_MODEL,
)
from src.tools.sql import engine
from src.tools.decorators import log_io

logger = logging.getLogger(__name__)

# Initialize Graphiti components lazily or handle imports gracefully
try:
    from graphiti_core import Graphiti
    from graphiti_core.embedder import OpenAIEmbedderConfig, OpenAIEmbedder
    from graphiti_core.llm_client import OpenAIClient, LLMConfig
    from graphiti_core.nodes import EpisodeType
except ImportError:
    logger.warning("graphiti-core not installed. Graphiti ingestion will not be available.")
    Graphiti = None


@tool
@log_io
async def ingest_database_metadata_tool():
    """
    Ingest database metadata (tables, columns) into the Knowledge Graph using Graphiti.
    This reads the schema from the configured SQL database and writes to Neo4j.
    """
    if Graphiti is None:
        return "Error: graphiti-core is not installed."

    if not GRAPH_DB_URL or not GRAPH_DB_USER or not GRAPH_DB_PASSWORD:
        return "Error: Graph DB credentials not configured."

    # Configure Graphiti
    # Using BASIC_API_KEY for LLM, assuming it's compatible with OpenAI Client
    llm_config = LLMConfig(
        api_key=BASIC_API_KEY,
        base_url=BASIC_BASE_URL,
        model=BASIC_MODEL,
    )
    # llm_client = OpenAIClient(config=llm_config)
    llm_client = OpenAIGenericClient(config=llm_config, max_tokens=8192)

    # Initialize AsyncOpenAI client with increased max_retries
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
    # Pass the custom client to OpenAIEmbedder
    embedding_llm = OpenAIEmbedder(config=embedding_llm_config, client=openai_client)
    
    rerank_llm_config = LLMConfig(
        api_key=BASIC_API_KEY,
        base_url=BASIC_BASE_URL,
        model="gte_rerank",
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

    try:
        inspector = inspect(engine)
        table_names = inspector.get_table_names()
        
        episodes = []
        
        # database level episode
        db_desc = f"Database {MYSQL_DATABASE} contains tables: {', '.join(table_names)}."
        episodes.append({
            'content': db_desc,
            'type': EpisodeType.text,
            'description': 'Database Overview'
        })
        episodes.append({
            'content': {
                'database_name': MYSQL_DATABASE,
                'tables': table_names,
                'db_type': 'MySQL',
                'ingested_at': datetime.now().isoformat(),
                "related_tables": [],
                "related_columns": [],
                "related_types": [],
            },
            'type': EpisodeType.json,
            'description': 'Database Metadata'
        })

        for table in table_names:
            # Table level
            columns = inspector.get_columns(table)
            col_names = [col['name'] for col in columns]
            
            table_text = f"Table {table} in database {MYSQL_DATABASE} has columns: {', '.join(col_names)}."
            episodes.append({
                'content': table_text,
                'type': EpisodeType.text,
                'description': f'Table {table} Overview'
            })
            
            table_meta = {
                'table_name': table,
                'database': MYSQL_DATABASE,
                'column_count': len(columns),
                'columns': [
                    {
                        'name': col['name'], 
                        'type': str(col['type']),
                        'nullable': col.get('nullable'),
                        'default': str(col.get('default')) if col.get('default') else None
                    } 
                    for col in columns
                ]
            }
            
            episodes.append({
                'content': table_meta,
                'type': EpisodeType.json,
                'description': f'Table {table} Metadata'
            })

            # Column level (Text descriptions for better semantic search)
            for col in columns:
                col_text = f"Column {col['name']} in table {table} is of type {col['type']}."
                if col.get('primary_key'):
                    col_text += " It is a primary key."
                if col.get('foreign_keys'):
                    col_text += f" It refers to {col['foreign_keys']}."
                
                episodes.append({
                    'content': col_text,
                    'type': EpisodeType.text,
                    'description': f'Column {col["name"]} Description'
                })

        logger.info(f"Generated {len(episodes)} episodes for ingestion.")

        # Batch add episodes
        for i, episode in enumerate(episodes):
            await graphiti.add_episode(
                name=f'DB Metadata {i}',
                episode_body=episode['content'] if isinstance(episode['content'], str) else json.dumps(episode['content']),
                source=episode['type'],
                source_description=episode['description'],
                reference_time=datetime.now(timezone.utc),
            )
            # Add delay to avoid rate limits
            await asyncio.sleep(1)
        
        return f"Successfully ingested metadata for {len(table_names)} tables with {len(episodes)} episodes."

    except Exception as e:
        logger.error(f"Graphiti ingestion failed: {e}", exc_info=True)
        return f"Error during ingestion: {e}"
    finally:
        await graphiti.close()
