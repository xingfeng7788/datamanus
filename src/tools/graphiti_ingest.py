import logging
import json
import os
import asyncio
from datetime import datetime, timezone
from typing import Annotated

from openai import AsyncOpenAI
from libs.graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
from langchain_core.tools import tool
from sqlalchemy import inspect, text, create_engine

from libs.graphiti_core.llm_client.openai_generic_client import OpenAIGenericClient
from libs.graphiti_core.nodes import EpisodeType
from src.config.env import (
    GRAPH_DB_URL,
    GRAPH_DB_USER,
    GRAPH_DB_PASSWORD,
    BASIC_API_KEY,
    BASIC_BASE_URL,
    MYSQL_DATABASE, BASIC_MODEL, BASIC_EMBEDDING_MODEL,
    MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD
)
# from src.tools.sql import engine # Removed hardcoded engine import
from src.tools.decorators import log_io

from src.utils.datetime_utils import get_cst_now

logger = logging.getLogger(__name__)

# ... (Graphiti import block remains same) ...

@tool
@log_io
async def ingest_database_metadata_tool(
    db_type: str = "mysql",
    host: str = None,
    port: int = None,
    username: str = None,
    password: str = None,
    database: str = None,
    table_names: list[str] = None,
    group_id: str = None,
):
    """
    Ingest database metadata (tables, columns, relationships, sample data) into the Knowledge Graph using Graphiti.
    This reads the schema from the provided SQL database and writes to Neo4j.
    If connection details are not provided, it falls back to the default environment configuration.
    """
    from src.utils.graphiti_utils import get_graphiti_client
    
    graphiti = get_graphiti_client()
    if graphiti is None:
        return "Error: Could not initialize Graphiti client (check logs for details)."

    # Determine connection details
    target_db_type = db_type or "mysql"
    target_host = host or MYSQL_HOST
    target_port = port or MYSQL_PORT
    target_username = username or MYSQL_USER
    target_password = password or MYSQL_PASSWORD
    target_database = database or MYSQL_DATABASE
    
    # Use provided group_id or fallback to database name
    target_group_id = group_id or target_database

    if not all([target_host, target_port, target_username, target_password, target_database]):
        return "Error: Missing database connection details."

    # Create Engine
    try:
        if target_db_type == "mysql":
            connection_string = f"mysql+pymysql://{target_username}:{target_password}@{target_host}:{target_port}/{target_database}"
        elif target_db_type == "postgresql":
            connection_string = f"postgresql://{target_username}:{target_password}@{target_host}:{target_port}/{target_database}"
        else:
            return f"Error: Unsupported database type {target_db_type}"
        
        target_engine = create_engine(connection_string)
    except Exception as e:
        return f"Error creating database engine: {e}"

    def extract_metadata():
        """Synchronous function to extract metadata to be run in a thread."""
        try:
            inspector = inspect(target_engine)
            all_tables = inspector.get_table_names()
            
            # Filter tables if table_names is provided
            if table_names:
                target_tables = [t for t in all_tables if t in table_names]
            else:
                target_tables = all_tables
            
            extracted_episodes = []
            
            # 数据库信息
            db_desc = f"Database {target_database} contains tables: {', '.join(target_tables)}."
            extracted_episodes.append({
                'content': db_desc,
                'type': EpisodeType.text,
                'description': 'Database Overview'
            })
            extracted_episodes.append({
                'content': {
                    'database_name': target_database,
                    'tables': target_tables,
                    'db_type': target_db_type,
                    'ingested_at': get_cst_now().isoformat(),
                },
                'type': EpisodeType.json,
                'description': 'Database Metadata'
            })

            for table in target_tables:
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
                    with target_engine.connect() as connection:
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
                        ref_table = fk.get('referred_table', 'unknown')
                        ref_cols = fk.get('referred_columns', [])
                        constrained = fk.get('constrained_columns', [])
                        fk_texts.append(f"Foreign Key from {', '.join(constrained)} to {ref_table}({', '.join(ref_cols)})")
                    desc_parts.append(f"Relationships: {'; '.join(fk_texts)}")

                extracted_episodes.append({
                    'content': ". ".join(desc_parts) + ".",
                    'type': EpisodeType.text,
                    'description': f'Detailed Table {table} Overview'
                })
                
                # Construct Rich JSON Metadata
                table_meta = {
                    'table_name': table,
                    'database': target_database,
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
                
                extracted_episodes.append({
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
                    
                    extracted_episodes.append({
                        'content': col_text,
                        'type': EpisodeType.text,
                        'description': f'Column {col["name"]} Description'
                    })
            
            return target_tables, extracted_episodes
        finally:
            target_engine.dispose()

    try:
        # Run heavy synchronous inspection in a thread
        logger.info(f"Starting metadata extraction for {target_database}...")
        table_names, episodes = await asyncio.to_thread(extract_metadata)
        logger.info(f"Metadata extraction complete. Found {len(table_names)} tables and generated {len(episodes)} episodes.")

        # Batch add episodes (Async)
        logger.info(f"Starting ingestion into Graphiti (Group ID: {target_group_id})...")
        for i, episode in enumerate(episodes):
            await graphiti.add_episode(
                name=f'DB Metadata {i}',
                episode_body=episode['content'] if isinstance(episode['content'], str) else json.dumps(episode['content'], default=str),
                source=episode['type'],
                source_description=episode['description'],
                reference_time=get_cst_now(),
                group_id=target_group_id
            )
            # Add delay to avoid rate limits
            await asyncio.sleep(0.5)
        
        return f"Successfully ingested metadata for {len(table_names)} tables with {len(episodes)} episodes."

    except Exception as e:
        logger.error(f"Graphiti ingestion failed: {e}", exc_info=True)
        return f"Error during ingestion: {e}"
    finally:
        await graphiti.close()

    