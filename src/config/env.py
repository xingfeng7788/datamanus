import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Reasoning LLM configuration (for complex reasoning tasks)
REASONING_MODEL = os.getenv("REASONING_MODEL", "o1-mini")
REASONING_BASE_URL = os.getenv("REASONING_BASE_URL")
REASONING_API_KEY = os.getenv("REASONING_API_KEY")

# Non-reasoning LLM configuration (for straightforward tasks)
BASIC_MODEL = os.getenv("BASIC_MODEL", "gpt-4o")
BASIC_BASE_URL = os.getenv("BASIC_BASE_URL")
BASIC_API_KEY = os.getenv("BASIC_API_KEY")
BASIC_EMBEDDING_MODEL = os.getenv("BASIC_EMBEDDING_MODEL")
BASIC_EMBEDDING_DIMS = os.getenv("BASIC_EMBEDDING_DIMS")
BASIC_RERRANK_MODEL = os.getenv("BASIC_RERRANK_MODEL")

# Vision-language LLM configuration (for tasks requiring visual understanding)
VL_MODEL = os.getenv("VL_MODEL", "gpt-4o")
IMAGE_GENERATE_MODEL = os.getenv("IMAGE_GENERATE_MODEL", "dall-e-3")
IMAGE_EDIT_MODEL = os.getenv("IMAGE_EDIT_MODEL", "dall-e-3")
VL_BASE_URL = os.getenv("VL_BASE_URL")
VL_API_KEY = os.getenv("VL_API_KEY")

# Chrome Instance configuration
CHROME_INSTANCE_PATH = os.getenv("CHROME_INSTANCE_PATH")

# Database configurations
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "langmanus")

META_MYSQL_HOST = os.getenv("META_MYSQL_HOST", "localhost")
META_MYSQL_PORT = int(os.getenv("META_MYSQL_PORT", 3306))
META_MYSQL_USER = os.getenv("META_MYSQL_USER", "root")
META_MYSQL_PASSWORD = os.getenv("META_MYSQL_PASSWORD", "")
META_MYSQL_DATABASE = os.getenv("META_MYSQL_DATABASE", "langmanus")

# Knowledge Base configurations
VECTOR_DB_URL = os.getenv("VECTOR_DB_URL", "http://localhost:6333")  # Example: Qdrant
VECTOR_DB_API_KEY = os.getenv("VECTOR_DB_API_KEY", "")
GRAPH_DB_URL = os.getenv("GRAPH_DB_URL", "bolt://localhost:7687")  # Example: Neo4j
GRAPH_DB_USER = os.getenv("GRAPH_DB_USER", "neo4j")
GRAPH_DB_PASSWORD = os.getenv("GRAPH_DB_PASSWORD", "password")
LANGGRAPH_RECURSION_LIMIT = int(os.getenv("LANGGRAPH_RECURSION_LIMIT", '25'))

# DashScope configuration (Alibaba Bailian)
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
TTS_MODEL = os.getenv("TTS_MODEL", "cosyvoice-v1")
ASR_MODEL = os.getenv("ASR_MODEL", "paraformer-v2")

# Audio Engine Selection
ASR_ENGINE = os.getenv("ASR_ENGINE", "dashscope")  # dashscope, openai, volcengine
TTS_ENGINE = os.getenv("TTS_ENGINE", "dashscope")  # dashscope, openai, edge, volcengine
