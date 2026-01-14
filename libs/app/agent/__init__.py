from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from libs.app.agent.base import BaseAgent
    from libs.app.agent.browser import BrowserAgent
    from libs.app.agent.mcp import MCPAgent
    from libs.app.agent.react import ReActAgent
    from libs.app.agent.swe import SWEAgent
    from libs.app.agent.toolcall import ToolCallAgent

_lazy_imports = {
    "BaseAgent": "libs.app.agent.base",
    "BrowserAgent": "libs.app.agent.browser",
    "MCPAgent": "libs.app.agent.mcp",
    "ReActAgent": "libs.app.agent.react",
    "SWEAgent": "libs.app.agent.swe",
    "ToolCallAgent": "libs.app.agent.toolcall",
}

def __getattr__(name):
    if name in _lazy_imports:
        module = __import__(_lazy_imports[name], fromlist=[name])
        return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = list(_lazy_imports.keys())