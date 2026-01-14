import logging
import json
import os
import asyncio
from datetime import datetime, timezone
from typing import Annotated

from openai import AsyncOpenAI
from libs.graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
from langchain_core.tools import tool
from sqlalchemy import inspect, text

from libs.graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient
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
    from libs.graphiti_core import Graphiti
    from libs.graphiti_core.embedder import OpenAIEmbedderConfig, OpenAIEmbedder
    from libs.graphiti_core.llm_client import OpenAIClient, LLMConfig
    from libs.graphiti_core.nodes import EpisodeType
except ImportError:
    logger.warning("graphiti-core not installed. Graphiti ingestion will not be available.")
    Graphiti = None


@tool
@log_io
async def ingest_database_metadata_tool():
    """
    Ingest database metadata (tables, columns, relationships, sample data) into the Knowledge Graph using Graphiti.
    This reads the schema from the configured SQL database and writes to Neo4j.
    """
    from src.utils.graphiti_utils import get_graphiti_client
    
    graphiti = get_graphiti_client()
    if graphiti is None:
        return "Error: Could not initialize Graphiti client (check logs for details)."

    try:
        inspector = inspect(engine)
        table_names = inspector.get_table_names()
        
        episodes = []
        
        # 数据库信息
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
            },
            'type': EpisodeType.json,
            'description': 'Database Metadata'
        })

        for table in table_names:
            # 表级别信息
            columns = inspector.get_columns(table)
            
            # Helper to safely get table comment
            try:
                table_comment = inspector.get_table_comment(table).get('text')
            except Exception:
                table_comment = None
            
            pks = inspector.get_pk_constraint(table).get('constrained_columns', [])
            fks = inspector.get_foreign_keys(table)
            indexes = inspector.get_indexes(table)
            
            # Fetch sample data
            try:
                with engine.connect() as connection:
                    result = connection.execute(text(f"SELECT * FROM `{table}` LIMIT 5"))
                    # Convert rows to dicts and serialize to ensure JSON compatibility
                    sample_rows = [dict(row._mapping) for row in result]
                    sample_rows = json.loads(json.dumps(sample_rows, default=str))
            except Exception as e:
                logger.warning(f"Could not fetch sample data for {table}: {e}")
                sample_rows = []

            # Construct Rich Text Description
            desc_parts = [f"Table '{table}'"]
            if table_comment:
                desc_parts.append(f"Description: {table_comment}")
            
            col_names = [col['name'] for col in columns]
            desc_parts.append(f"Columns: {', '.join(col_names)}")
            
            if pks:
                desc_parts.append(f"Primary Keys: {', '.join(pks)}")
            
            if fks:
                fk_texts = []
                for fk in fks:
                    # fk['referred_table'] might be None or string
                    ref_table = fk.get('referred_table', 'unknown')
                    ref_cols = fk.get('referred_columns', [])
                    constrained = fk.get('constrained_columns', [])
                    fk_texts.append(f"Foreign Key from {', '.join(constrained)} to {ref_table}({', '.join(ref_cols)})")
                desc_parts.append(f"Relationships: {'; '.join(fk_texts)}")

            episodes.append({
                'content': ". ".join(desc_parts) + ".",
                'type': EpisodeType.text,
                'description': f'Detailed Table {table} Overview'
            })
            
            # Construct Rich JSON Metadata
            table_meta = {
                'table_name': table,
                'database': MYSQL_DATABASE,
                'comment': table_comment,
                'column_count': len(columns),
                'columns': [
                    {
                        'name': col['name'], 
                        'type': str(col['type']),
                        'nullable': col.get('nullable'),
                        'default': str(col.get('default')) if col.get('default') else None,
                        'comment': col.get('comment'),
                        'is_primary_key': col['name'] in pks
                    } 
                    for col in columns
                ],
                'constraints': {
                    'primary_keys': pks,
                    'foreign_keys': [
                        {
                            'constrained_columns': fk.get('constrained_columns'),
                            'referred_table': fk.get('referred_table'),
                            'referred_columns': fk.get('referred_columns')
                        } for fk in fks
                    ],
                    'indexes': [
                        {
                            'name': idx.get('name'),
                            'column_names': idx.get('column_names'),
                            'unique': idx.get('unique')
                        } for idx in indexes
                    ]
                },
                'sample_data': sample_rows
            }
            
            episodes.append({
                'content': table_meta,
                'type': EpisodeType.json,
                'description': f'Table {table} Detailed Metadata & Samples'
            })

            # 列级文本集数（保留用于具体细分搜索）
            for col in columns:
                col_text = f"Column {col['name']} in table {table} is of type {col['type']}."
                if col.get('comment'):
                     col_text += f" Description: {col['comment']}."
                if col['name'] in pks:
                    col_text += " It is a primary key."
                
                # Check if this column is part of any FK
                related_fks = [fk for fk in fks if col['name'] in fk.get('constrained_columns', [])]
                if related_fks:
                    for fk in related_fks:
                         col_text += f" It refers to {fk.get('referred_table')}.{fk.get('referred_columns')}."
                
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
                # Ensure JSON dumps handles datetimes via default=str for safety across all episode types if needed
                episode_body=episode['content'] if isinstance(episode['content'], str) else json.dumps(episode['content'], default=str),
                source=episode['type'],
                source_description=episode['description'],
                reference_time=datetime.now(),
            )
            # Add delay to avoid rate limits
            await asyncio.sleep(1)
        
        return f"Successfully ingested metadata for {len(table_names)} tables with {len(episodes)} episodes."

    except Exception as e:
        logger.error(f"Graphiti ingestion failed: {e}", exc_info=True)
        return f"Error during ingestion: {e}"
    finally:
        await graphiti.close()