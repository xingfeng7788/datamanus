from .env import (
    # Other configurations
    CHROME_INSTANCE_PATH,
    # Database configurations
    MYSQL_HOST,
    MYSQL_PORT,
    MYSQL_USER,
    MYSQL_PASSWORD,
    MYSQL_DATABASE,
    # Knowledge Base configurations
    VECTOR_DB_URL,
    VECTOR_DB_API_KEY,
    GRAPH_DB_URL,
    GRAPH_DB_USER,
    GRAPH_DB_PASSWORD,
)
from .tools import TAVILY_MAX_RESULTS

# Team configuration
TEAM_MEMBERS = ["researcher", "coder", "browser", "reporter", "data_analyst", "vision", "file_analyst"]

__all__ = [
    # Other configurations
    "TEAM_MEMBERS",
    "TAVILY_MAX_RESULTS",
    "CHROME_INSTANCE_PATH",
    # Database configurations
    "MYSQL_HOST",
    "MYSQL_PORT",
    "MYSQL_USER",
    "MYSQL_PASSWORD",
    "MYSQL_DATABASE",
    # Knowledge Base configurations
    "VECTOR_DB_URL",
    "VECTOR_DB_API_KEY",
    "GRAPH_DB_URL",
    "GRAPH_DB_USER",
    "GRAPH_DB_PASSWORD",
]
