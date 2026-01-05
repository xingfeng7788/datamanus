import logging
from typing import Annotated, List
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

logger = logging.getLogger(__name__)

# Create SQLAlchemy engine
# Construct connection string: mysql+pymysql://user:password@host:port/database
CONNECTION_STRING = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
engine = create_engine(CONNECTION_STRING)


@tool
@log_io
def execute_sql_tool(
    query: Annotated[str, "The SQL query to execute."]
):
    """Execute a SQL query against the database and return the results. Only read-only operations (SELECT, SHOW, DESCRIBE, EXPLAIN) are allowed. Please use LIMIT 100 by default for SELECT queries unless otherwise specified."""
    logger.info(f"Executing SQL query: {query}")
    parser = ParsedQuery(sql_statement=query)
    if not parser.is_select():
        return "Error: Only read-only operations (SELECT, SHOW, DESCRIBE, EXPLAIN) are allowed. INSERT, UPDATE, DELETE, and other modification operations are forbidden."

    # Automatically apply LIMIT 100 if no limit is specified in a SELECT query
    if parser.is_select() and parser.limit is None:
        query = parser.set_or_update_query_limit(100)
        logger.info(f"Applied default limit 100. New query: {query}")

    try:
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
def list_tables_tool():
    """List all tables in the database."""
    try:
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        return f"Tables: {tables}"
    except Exception as e:
        logger.error(f"Failed to list tables: {e}")
        return f"Error: {e}"


@tool
@log_io
def get_schema_tool(
    table_name: Annotated[str, "The name of the table to get the schema for."]
):
    """Get the schema (CREATE TABLE statement equivalent or column info) for a specific table."""
    try:
        inspector = inspect(engine)
        columns = inspector.get_columns(table_name)
        schema_info = []
        for col in columns:
            schema_info.append(f"{col['name']} ({col['type']})")
        return f"Schema for {table_name}:\n" + "\n".join(schema_info)
    except Exception as e:
        logger.error(f"Failed to get schema for {table_name}: {e}")
        return f"Error: {e}"
