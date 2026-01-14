from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from libs.app.tool.base import BaseTool
    from libs.app.tool.bash import Bash
    from libs.app.tool.browser_use_tool import BrowserUseTool
    from libs.app.tool.crawl4ai import Crawl4aiTool
    from libs.app.tool.create_chat_completion import CreateChatCompletion
    from libs.app.tool.planning import PlanningTool
    from libs.app.tool.str_replace_editor import StrReplaceEditor
    from libs.app.tool.terminate import Terminate
    from libs.app.tool.tool_collection import ToolCollection
    from libs.app.tool.web_search import WebSearch

_lazy_imports = {
    "BaseTool": "libs.app.tool.base",
    "Bash": "libs.app.tool.bash",
    "BrowserUseTool": "libs.app.tool.browser_use_tool",
    "Crawl4aiTool": "libs.app.tool.crawl4ai",
    "CreateChatCompletion": "libs.app.tool.create_chat_completion",
    "PlanningTool": "libs.app.tool.planning",
    "StrReplaceEditor": "libs.app.tool.str_replace_editor",
    "Terminate": "libs.app.tool.terminate",
    "ToolCollection": "libs.app.tool.tool_collection",
    "WebSearch": "libs.app.tool.web_search",
}

def __getattr__(name):
    if name in _lazy_imports:
        module = __import__(_lazy_imports[name], fromlist=[name])
        return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = list(_lazy_imports.keys())