import json
import threading
import tomllib
import os
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Import model_factory for database-based model configuration
try:
    from src.service.model_factory import model_factory
    from src.models.model_config import ModelType
    MODEL_FACTORY_AVAILABLE = True
except ImportError:
    MODEL_FACTORY_AVAILABLE = False


def get_project_root() -> Path:
    """Get the project root directory"""
    return Path(__file__).resolve().parent.parent.parent


PROJECT_ROOT = get_project_root()
WORKSPACE_ROOT = PROJECT_ROOT / "workspace"


class LLMSettings(BaseModel):
    model: str = Field(..., description="Model name")
    base_url: str = Field(..., description="API base URL")
    api_key: str = Field(..., description="API key")
    max_tokens: int = Field(4096, description="Maximum number of tokens per request")
    max_input_tokens: Optional[int] = Field(
        None,
        description="Maximum input tokens to use across all requests (None for unlimited)",
    )
    temperature: float = Field(1.0, description="Sampling temperature")
    api_type: str = Field(..., description="Azure, Openai, or Ollama")
    api_version: str = Field(..., description="Azure Openai version if AzureOpenai")


class ProxySettings(BaseModel):
    server: str = Field(None, description="Proxy server address")
    username: Optional[str] = Field(None, description="Proxy username")
    password: Optional[str] = Field(None, description="Proxy password")


class SearchSettings(BaseModel):
    engine: str = Field(default="Google", description="Search engine the llm to use")
    fallback_engines: List[str] = Field(
        default_factory=lambda: ["DuckDuckGo", "Baidu", "Bing"],
        description="Fallback search engines to try if the primary engine fails",
    )
    retry_delay: int = Field(
        default=60,
        description="Seconds to wait before retrying all engines again after they all fail",
    )
    max_retries: int = Field(
        default=3,
        description="Maximum number of times to retry all engines when all fail",
    )
    lang: str = Field(
        default="en",
        description="Language code for search results (e.g., en, zh, fr)",
    )
    country: str = Field(
        default="us",
        description="Country code for search results (e.g., us, cn, uk)",
    )


class RunflowSettings(BaseModel):
    use_data_analysis_agent: bool = Field(
        default=False, description="Enable data analysis agent in run flow"
    )


class BrowserSettings(BaseModel):
    headless: bool = Field(False, description="Whether to run browser in headless mode")
    disable_security: bool = Field(
        True, description="Disable browser security features"
    )
    extra_chromium_args: List[str] = Field(
        default_factory=list, description="Extra arguments to pass to the browser"
    )
    chrome_instance_path: Optional[str] = Field(
        None, description="Path to a Chrome instance to use"
    )
    wss_url: Optional[str] = Field(
        None, description="Connect to a browser instance via WebSocket"
    )
    cdp_url: Optional[str] = Field(
        None, description="Connect to a browser instance via CDP"
    )
    proxy: Optional[ProxySettings] = Field(
        None, description="Proxy settings for the browser"
    )
    max_content_length: int = Field(
        2000, description="Maximum length for content retrieval operations"
    )


class SandboxSettings(BaseModel):
    """Configuration for the execution sandbox"""

    use_sandbox: bool = Field(False, description="Whether to use the sandbox")
    image: str = Field("python:3.12-slim", description="Base image")
    work_dir: str = Field("/workspace", description="Container working directory")
    memory_limit: str = Field("512m", description="Memory limit")
    cpu_limit: float = Field(1.0, description="CPU limit")
    timeout: int = Field(300, description="Default command timeout (seconds)")
    network_enabled: bool = Field(
        False, description="Whether network access is allowed"
    )


class DaytonaSettings(BaseModel):
    daytona_api_key: str
    daytona_server_url: Optional[str] = Field(
        "https://app.daytona.io/api", description=""
    )
    daytona_target: Optional[str] = Field("us", description="enum ['eu', 'us']")
    sandbox_image_name: Optional[str] = Field("whitezxj/sandbox:0.1.0", description="")
    sandbox_entrypoint: Optional[str] = Field(
        "/usr/bin/supervisord -n -c /etc/supervisor/conf.d/supervisord.conf",
        description="",
    )
    # sandbox_id: Optional[str] = Field(
    #     None, description="ID of the daytona sandbox to use, if any"
    # )
    VNC_password: Optional[str] = Field(
        "123456", description="VNC password for the vnc service in sandbox"
    )


class MCPServerConfig(BaseModel):
    """Configuration for a single MCP server"""

    type: str = Field(..., description="Server connection type (sse or stdio)")
    url: Optional[str] = Field(None, description="Server URL for SSE connections")
    command: Optional[str] = Field(None, description="Command for stdio connections")
    args: List[str] = Field(
        default_factory=list, description="Arguments for stdio command"
    )


class MCPSettings(BaseModel):
    """Configuration for MCP (Model Context Protocol)"""

    server_reference: str = Field(
        "app.mcp.server", description="Module reference for the MCP server"
    )
    servers: Dict[str, MCPServerConfig] = Field(
        default_factory=dict, description="MCP server configurations"
    )

    @classmethod
    def load_server_config(cls) -> Dict[str, MCPServerConfig]:
        """Load MCP server configuration from JSON file"""
        config_path = PROJECT_ROOT / "config" / "mcp.json"

        try:
            config_file = config_path if config_path.exists() else None
            if not config_file:
                return {}

            with config_file.open() as f:
                data = json.load(f)
                servers = {}

                for server_id, server_config in data.get("mcpServers", {}).items():
                    servers[server_id] = MCPServerConfig(
                        type=server_config["type"],
                        url=server_config.get("url"),
                        command=server_config.get("command"),
                        args=server_config.get("args", []),
                    )
                return servers
        except Exception as e:
            raise ValueError(f"Failed to load MCP server config: {e}")


class AppConfig(BaseModel):
    llm: Dict[str, LLMSettings]
    sandbox: Optional[SandboxSettings] = Field(
        None, description="Sandbox configuration"
    )
    browser_config: Optional[BrowserSettings] = Field(
        None, description="Browser configuration"
    )
    search_config: Optional[SearchSettings] = Field(
        None, description="Search configuration"
    )
    mcp_config: Optional[MCPSettings] = Field(None, description="MCP configuration")
    run_flow_config: Optional[RunflowSettings] = Field(
        None, description="Run flow configuration"
    )
    daytona_config: Optional[DaytonaSettings] = Field(
        None, description="Daytona configuration"
    )

    class Config:
        arbitrary_types_allowed = True


class Config:
    _instance = None
    _lock = threading.Lock()
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not self._initialized:
            with self._lock:
                if not self._initialized:
                    self._config = None
                    self._load_initial_config()
                    self._initialized = True

    @staticmethod
    def _get_config_path() -> Path:
        root = PROJECT_ROOT
        config_path = root / "config" / "config.toml"
        if config_path.exists():
            return config_path
        example_path = root / "config" / "config.example.toml"
        if example_path.exists():
            return example_path
        raise FileNotFoundError("No configuration file found in config directory")

    def _load_config(self) -> dict:
        config_path = self._get_config_path()
        with config_path.open("rb") as f:
            return tomllib.load(f)

    def _load_initial_config(self):
        # Fallback to loading from TOML if available
        try:
            raw_config = self._load_config()
        except FileNotFoundError:
            raw_config = {}

        # --- LLM Settings ---
        base_llm = raw_config.get("llm", {})
        
        # Helper to get from Env or TOML
        def get_setting(env_key, toml_dict, key, default=None):
            val = os.getenv(env_key)
            if val is not None:
                # Handle boolean strings
                if str(val).lower() in ("true", "1"): return True
                if str(val).lower() in ("false", "0"): return False
                # Handle numeric strings if default is number
                if isinstance(default, int):
                    try: return int(val)
                    except: pass
                if isinstance(default, float):
                    try: return float(val)
                    except: pass
                return val
            return toml_dict.get(key, default)

        # Try to get LLM config from model_factory (database) first
        default_settings = None
        if MODEL_FACTORY_AVAILABLE:
            try:
                db_config = model_factory.get_llm_config(ModelType.LLM)
                if db_config.get("model") and db_config.get("api_key"):
                    default_settings = {
                        "model": db_config.get("model"),
                        "base_url": db_config.get("base_url"),
                        "api_key": db_config.get("api_key"),
                        "max_tokens": db_config.get("max_tokens", 4096),
                        "max_input_tokens": db_config.get("max_input_tokens"),
                        "temperature": db_config.get("temperature", 1.0),
                        "api_type": db_config.get("api_type", ""),
                        "api_version": db_config.get("api_version", ""),
                    }
            except Exception:
                pass
        
        # Fallback to env vars or TOML config
        if default_settings is None:
            default_settings = {
                "model": get_setting("LLM_MODEL", base_llm, "model"),
                "base_url": get_setting("LLM_BASE_URL", base_llm, "base_url"),
                "api_key": get_setting("LLM_API_KEY", base_llm, "api_key"),
                "max_tokens": get_setting("LLM_MAX_TOKENS", base_llm, "max_tokens", 4096),
                "max_input_tokens": get_setting("LLM_MAX_INPUT_TOKENS", base_llm, "max_input_tokens"),
                "temperature": get_setting("LLM_TEMPERATURE", base_llm, "temperature", 1.0),
                "api_type": get_setting("LLM_API_TYPE", base_llm, "api_type", ""),
                "api_version": get_setting("LLM_API_VERSION", base_llm, "api_version", ""),
            }

        # Handle specific LLM overrides (like vision) from env vars if defined
        # We assume a fixed set of overrides or check TOML for others
        llm_overrides = {
            k: v for k, v in raw_config.get("llm", {}).items() if isinstance(v, dict)
        }
        
        # Try to get Vision config from model_factory (database) first
        vision_settings = None
        if MODEL_FACTORY_AVAILABLE:
            try:
                vl_config = model_factory.get_llm_config(ModelType.VL)
                if vl_config.get("model") and vl_config.get("api_key"):
                    vision_settings = default_settings.copy()
                    vision_settings["model"] = vl_config.get("model")
                    vision_settings["base_url"] = vl_config.get("base_url")
                    vision_settings["api_key"] = vl_config.get("api_key")
                    if vl_config.get("max_tokens"):
                        vision_settings["max_tokens"] = vl_config.get("max_tokens")
                    if vl_config.get("temperature"):
                        vision_settings["temperature"] = vl_config.get("temperature")
                    llm_overrides["vision"] = vision_settings
            except Exception:
                pass
        
        # Fallback: Check for specific Vision override in Env
        if vision_settings is None:
            vision_model = os.getenv("LLM_VISION_MODEL")
            if vision_model:
                vision_settings = default_settings.copy()
                vision_settings["model"] = vision_model
                if os.getenv("LLM_VISION_BASE_URL"): vision_settings["base_url"] = os.getenv("LLM_VISION_BASE_URL")
                if os.getenv("LLM_VISION_API_KEY"): vision_settings["api_key"] = os.getenv("LLM_VISION_API_KEY")
                if os.getenv("LLM_VISION_MAX_TOKENS"): 
                    try: vision_settings["max_tokens"] = int(os.getenv("LLM_VISION_MAX_TOKENS"))
                    except: pass
                if os.getenv("LLM_VISION_TEMPERATURE"): 
                    try: vision_settings["temperature"] = float(os.getenv("LLM_VISION_TEMPERATURE"))
                    except: pass
                llm_overrides["vision"] = vision_settings

        # --- Browser Config ---
        browser_config = raw_config.get("browser", {})
        
        browser_settings = None
        # Check if any browser env var is set or toml config exists
        if browser_config or any(k.startswith("BROWSER_") for k in os.environ):
            proxy_config = browser_config.get("proxy", {})
            proxy_settings = None
            
            p_server = os.getenv("BROWSER_PROXY_SERVER") or proxy_config.get("server")
            if p_server:
                proxy_settings = ProxySettings(
                    server=p_server,
                    username=os.getenv("BROWSER_PROXY_USERNAME") or proxy_config.get("username"),
                    password=os.getenv("BROWSER_PROXY_PASSWORD") or proxy_config.get("password")
                )

            browser_settings = BrowserSettings(
                headless=get_setting("BROWSER_HEADLESS", browser_config, "headless", False),
                disable_security=get_setting("BROWSER_DISABLE_SECURITY", browser_config, "disable_security", True),
                extra_chromium_args=browser_config.get("extra_chromium_args", []), # List handling might need explicit parsing if env var
                chrome_instance_path=get_setting("BROWSER_CHROME_INSTANCE_PATH", browser_config, "chrome_instance_path"),
                wss_url=get_setting("BROWSER_WSS_URL", browser_config, "wss_url"),
                cdp_url=get_setting("BROWSER_CDP_URL", browser_config, "cdp_url"),
                max_content_length=get_setting("BROWSER_MAX_CONTENT_LENGTH", browser_config, "max_content_length", 2000),
                proxy=proxy_settings
            )

        # --- Search Config ---
        search_config = raw_config.get("search", {})
        search_settings = None
        if search_config or any(k.startswith("SEARCH_") for k in os.environ):
            search_settings = SearchSettings(
                engine=get_setting("SEARCH_ENGINE", search_config, "engine", "Google"),
                # fallback_engines handling omitted for brevity in env var parsing for lists
                retry_delay=get_setting("SEARCH_RETRY_DELAY", search_config, "retry_delay", 60),
                max_retries=get_setting("SEARCH_MAX_RETRIES", search_config, "max_retries", 3),
                lang=get_setting("SEARCH_LANG", search_config, "lang", "en"),
                country=get_setting("SEARCH_COUNTRY", search_config, "country", "us")
            )

        # --- Sandbox Config ---
        sandbox_config = raw_config.get("sandbox", {})
        sandbox_settings = SandboxSettings(
            use_sandbox=get_setting("SANDBOX_USE_SANDBOX", sandbox_config, "use_sandbox", False),
            image=get_setting("SANDBOX_IMAGE", sandbox_config, "image", "python:3.12-slim"),
            work_dir=get_setting("SANDBOX_WORK_DIR", sandbox_config, "work_dir", "/workspace"),
            memory_limit=get_setting("SANDBOX_MEMORY_LIMIT", sandbox_config, "memory_limit", "512m"),
            cpu_limit=get_setting("SANDBOX_CPU_LIMIT", sandbox_config, "cpu_limit", 1.0),
            timeout=get_setting("SANDBOX_TIMEOUT", sandbox_config, "timeout", 300),
            network_enabled=get_setting("SANDBOX_NETWORK_ENABLED", sandbox_config, "network_enabled", False)
        )

        # --- Daytona Config ---
        daytona_config = raw_config.get("daytona", {})
        daytona_settings = DaytonaSettings(
            daytona_api_key=get_setting("DAYTONA_API_KEY", daytona_config, "daytona_api_key", ""),
            daytona_server_url=get_setting("DAYTONA_SERVER_URL", daytona_config, "daytona_server_url", "https://app.daytona.io/api"),
            daytona_target=get_setting("DAYTONA_TARGET", daytona_config, "daytona_target", "us"),
            sandbox_image_name=get_setting("DAYTONA_SANDBOX_IMAGE_NAME", daytona_config, "sandbox_image_name", "whitezxj/sandbox:0.1.0"),
            sandbox_entrypoint=get_setting("DAYTONA_SANDBOX_ENTRYPOINT", daytona_config, "sandbox_entrypoint", "/usr/bin/supervisord -n -c /etc/supervisor/conf.d/supervisord.conf"),
            VNC_password=get_setting("DAYTONA_VNC_PASSWORD", daytona_config, "VNC_password", "123456")
        )

        # --- MCP Config ---
        mcp_config = raw_config.get("mcp", {})
        mcp_servers = MCPSettings.load_server_config() # Keep loading JSON for servers as it's complex structure
        mcp_settings = MCPSettings(
            server_reference=get_setting("MCP_SERVER_REFERENCE", mcp_config, "server_reference", "app.mcp.server"),
            servers=mcp_servers
        )

        # --- Runflow Config ---
        run_flow_config = raw_config.get("runflow", {})
        run_flow_settings = RunflowSettings(
            use_data_analysis_agent=get_setting("RUNFLOW_USE_DATA_ANALYSIS_AGENT", run_flow_config, "use_data_analysis_agent", False)
        )

        config_dict = {
            "llm": {
                "default": default_settings,
                **{
                    name: {**default_settings, **override_config}
                    for name, override_config in llm_overrides.items()
                },
            },
            "sandbox": sandbox_settings,
            "browser_config": browser_settings,
            "search_config": search_settings,
            "mcp_config": mcp_settings,
            "run_flow_config": run_flow_settings,
            "daytona_config": daytona_settings,
        }

        self._config = AppConfig(**config_dict)

    @property
    def llm(self) -> Dict[str, LLMSettings]:
        return self._config.llm

    @property
    def sandbox(self) -> SandboxSettings:
        return self._config.sandbox

    @property
    def daytona(self) -> DaytonaSettings:
        return self._config.daytona_config

    @property
    def browser_config(self) -> Optional[BrowserSettings]:
        return self._config.browser_config

    @property
    def search_config(self) -> Optional[SearchSettings]:
        return self._config.search_config

    @property
    def mcp_config(self) -> MCPSettings:
        """Get the MCP configuration"""
        return self._config.mcp_config

    @property
    def run_flow_config(self) -> RunflowSettings:
        """Get the Run Flow configuration"""
        return self._config.run_flow_config

    @property
    def workspace_root(self) -> Path:
        """Get the workspace root directory"""
        return WORKSPACE_ROOT

    @property
    def root_path(self) -> Path:
        """Get the root path of the application"""
        return PROJECT_ROOT


config = Config()
