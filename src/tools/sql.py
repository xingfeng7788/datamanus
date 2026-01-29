import logging
import json
from typing import Annotated, List, Optional
from langchain_core.tools import tool
from sqlalchemy import create_engine, text, inspect
from .decorators import log_io
from src.config import (
    MYSQL_HOST,
    MYSQL_PORT,
    MYSQL_USER,
    MYSQL_PASSWORD,
    MYSQL_DATABASE,
)
from ..utils.sql_parse import ParsedQuery
from src.database import SessionLocal
from src.models.admin import DatabaseConfig

logger = logging.getLogger(__name__)

# Engine cache to avoid recreating engines constantly
_engine_cache = {}

def get_engine(db_id: Optional[int] = None):
    """
    Get a SQLAlchemy engine.
    If db_id is None, returns the default engine (env vars).
    If db_id is provided, looks up configuration from DB.
    """
    if db_id is None:
        cache_key = "default"
    else:
        cache_key = f"db_{db_id}"
        
    if cache_key in _engine_cache:
        return _engine_cache[cache_key]

    connect_args = {}
    if db_id is None:
        # Default connection
        conn_str = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
    else:
        # Fetch from DB
        session = SessionLocal()
        try:
            config = session.query(DatabaseConfig).filter(DatabaseConfig.id == db_id).first()
            if not config:
                raise ValueError(f"Database configuration with ID {db_id} not found.")
            
            if config.db_type == "mysql":
                conn_str = f"mysql+pymysql://{config.username}:{config.password}@{config.host}:{config.port}/{config.database}"
            elif config.db_type == "postgresql":
                conn_str = f"postgresql://{config.username}:{config.password}@{config.host}:{config.port}/{config.database}"
                if config.schema:
                    connect_args["options"] = f"-c search_path={config.schema}"
            else:
                raise ValueError(f"Unsupported database type: {config.db_type}")
        finally:
            session.close()

    engine = create_engine(conn_str, connect_args=connect_args) if connect_args else create_engine(conn_str)
    _engine_cache[cache_key] = engine
    return engine

@tool
@log_io
def list_databases_tool():
    """
    List all available database configurations with detailed metadata.
    Returns a JSON string containing a list of database configurations.
    Use this to find the correct 'database_id' for your analysis.
    """
    session = SessionLocal()
    try:
        configs = session.query(DatabaseConfig).all()
        results = []
        
        # Add default system DB if configured in env
        # (Optional, but good for completeness if the agent can use default)
        # However, get_engine(None) uses it.
        # Let's just list the dynamic ones for now as they are the "choices".
        # If configs is empty, we return empty list or message.
        
        for c in configs:
            results.append({
                "id": c.id,
                "name": c.name,
                "type": c.db_type,
                "database": c.database,
                "comment": c.comment,
                "created_at": c.created_at.isoformat() if c.created_at else None
            })
            
        if not results:
             return json.dumps([{"id": None, "name": "System Default", "type": "mysql", "database": MYSQL_DATABASE, "note": "Default environment database"}])

        return json.dumps(results, indent=2)
    except Exception as e:
        logger.error(f"Failed to list databases: {e}")
        return f"Error: {e}"
    finally:
        session.close()

@tool
@log_io
def execute_sql_tool(
    query: Annotated[str, "The SQL query to execute. For PostgreSQL, please use schema-qualified table names (e.g., 'schema'.'table') if a schema is defined."],
    database_id: Annotated[Optional[int], "The ID of the database to query. Leave empty for default."] = None
):
    """Execute a SQL query against the specified database (or default) and return the results. Only read-only operations (SELECT, SHOW, DESCRIBE, EXPLAIN) are allowed. Please use LIMIT 100 by default for SELECT queries unless otherwise specified."""
    logger.info(f"Executing SQL query: {query} on DB {database_id}")
    parser = ParsedQuery(sql_statement=query)
    if not parser.is_select():
        return "Error: Only read-only operations (SELECT, SHOW, DESCRIBE, EXPLAIN) are allowed. INSERT, UPDATE, DELETE, and other modification operations are forbidden."

    # Automatically apply LIMIT 100 if no limit is specified in a SELECT query
    if parser.is_select() and parser.limit is None:
        query = parser.set_or_update_query_limit(100)
        logger.info(f"Applied default limit 100. New query: {query}")

    try:
        engine = get_engine(database_id)
        with engine.connect() as connection:
            result = connection.execute(text(query))
            if result.returns_rows:
                columns = list(result.keys())
                rows = [list(row) for row in result.fetchall()]
                return f"Columns: {columns}\nRows: {rows}"
            else:
                return "Query executed successfully, but no rows were returned."
    except Exception as e:
        logger.error(f"SQL Execution failed: {e}")
        return f"Error: {e}"


@tool
@log_io
def list_tables_tool(
    database_id: Annotated[Optional[int], "The ID of the database to list tables from. Leave empty for default."] = None
):
    """List all tables in the specified database (or default)."""
    try:
        engine = get_engine(database_id)
        
        schema_name = None
        db_type = "mysql"
        if database_id:
            session = SessionLocal()
            try:
                config = session.query(DatabaseConfig).filter(DatabaseConfig.id == database_id).first()
                if config:
                    schema_name = config.schema
                    db_type = config.db_type
            finally:
                session.close()
                
        inspector = inspect(engine)
        tables = inspector.get_table_names(schema=schema_name)
        
        if db_type == "postgresql" and schema_name:
            # Prefix tables with schema to encourage agent to use them in generated SQL
            tables = [f'"{schema_name}"."{t}"' for t in tables]
            
        return f"Tables: {tables}"
    except Exception as e:
        logger.error(f"Failed to list tables: {e}")
        return f"Error: {e}"


@tool
@log_io
def get_schema_tool(
    table_name: Annotated[str, "The name of the table to get the schema for."],
    database_id: Annotated[Optional[int], "The ID of the database to get schema from. Leave empty for default."] = None
):
    """Get the schema (CREATE TABLE statement equivalent or column info) for a specific table in the specified database (or default)."""
    try:
        engine = get_engine(database_id)
        
        schema_name = None
        if database_id:
            session = SessionLocal()
            try:
                config = session.query(DatabaseConfig).filter(DatabaseConfig.id == database_id).first()
                if config and config.schema:
                    schema_name = config.schema
            finally:
                session.close()

        # If table_name is already qualified like "schema"."table", try to strip it
        # to avoid double schema prefixing if inspector.get_columns is called with schema
        clean_table_name = table_name
        if "." in table_name:
            # Simple split, might need better parsing if dots are in quotes
            parts = table_name.replace('"', '').split('.')
            if len(parts) == 2:
                schema_name = parts[0]
                clean_table_name = parts[1]

        inspector = inspect(engine)
        columns = inspector.get_columns(clean_table_name, schema=schema_name)
        schema_info = []
        for col in columns:
            schema_info.append(f"{col['name']} ({col['type']})")
        
        display_name = f'"{schema_name}"."{clean_table_name}"' if schema_name else clean_table_name
        return f"Schema for {display_name}:\n" + "\n".join(schema_info)
    except Exception as e:
        logger.error(f"Failed to get schema for {table_name}: {e}")
        return f"Error: {e}"