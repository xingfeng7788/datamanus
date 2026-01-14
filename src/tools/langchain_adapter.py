from typing import Any, Dict, Optional, Type, List
import json
from pydantic import BaseModel, Field, create_model
from langchain_core.tools import BaseTool, ToolException
from libs.app.tool.base import BaseTool as OpenManusBaseTool, ToolResult

TYPE_MAPPING = {
    "string": str,
    "integer": int,
    "number": float,
    "boolean": bool,
    "array": list,
    "object": dict
}


def _json_schema_to_pydantic(schema: Dict[str, Any], model_name: str) -> Type[BaseModel]:
    """Convert a simple JSON Schema parameters dict to a Pydantic model."""
    if not schema or "properties" not in schema:
        return create_model(model_name)

    fields = {}
    required_fields = set(schema.get("required", []))

    for field_name, field_info in schema["properties"].items():
        field_type_str = field_info.get("type", "string")
        
        if "enum" in field_info:
            from typing import Literal
            # Create a Literal type for the enum values
            # Note: Literal requires values to be hashable (strings, ints, etc.)
            enum_values = tuple(field_info["enum"])
            python_type = Literal[enum_values]
        else:
            # Handle enum which might be string but has specific values
            # For simplicity, we use the base type
            python_type = TYPE_MAPPING.get(field_type_str, Any)

        description = field_info.get("description", "")

        if field_name in required_fields:
            fields[field_name] = (python_type, Field(description=description))
        else:
            default = field_info.get("default", None)
            fields[field_name] = (Optional[python_type], Field(default=default, description=description))

    return create_model(model_name, **fields)


class OpenManusToolWrapper(BaseTool):
    """Wrapper to use OpenManus tools as LangChain tools."""

    name: str
    description: str
    args_schema: Type[BaseModel]
    openmanus_tool: OpenManusBaseTool = Field(exclude=True)

    def __init__(self, tool: OpenManusBaseTool, **kwargs):
        # Generate args_schema from tool.parameters
        schema_name = f"{tool.name}Schema"
        args_schema = _json_schema_to_pydantic(tool.parameters, schema_name)

        super().__init__(
            name=tool.name,
            description=tool.description,
            args_schema=args_schema,
            openmanus_tool=tool,
            **kwargs
        )

    def _run(self, *args, **kwargs):
        """Synchronous execution - not supported by OpenManus tools typically."""
        # We can try to run async in sync if needed, but it's better to raise error
        # or use asyncio.run if we are sure there is no loop running (which is rarely the case in agents)
        raise NotImplementedError("OpenManus tools are async-only. Please use ajoin or invoke async.")

    async def _arun(self, *args, **kwargs):
        """Asynchronous execution."""
        try:
            # OpenManus tools expect named arguments (kwargs)
            result = await self.openmanus_tool.execute(**kwargs)

            output_str = str(result)
            # Handle ToolResult
            if isinstance(result, ToolResult):
                if result.error:
                    # Return error as string so the agent sees it
                    return f"Error: {result.error}"
                output_str = str(result.output)

            # BrowserUseTool 用于附加状态的特殊处理
            if self.name == "browser_use" and hasattr(self.openmanus_tool, "get_current_state"):
                try:
                    state_res = await self.openmanus_tool.get_current_state()
                    if state_res and not state_res.error:
                        # Append state info to result
                        output_str += f"\n\n[BROWSER STATE]\n{state_res.output}"
                except Exception:
                    pass # Ignore state fetch errors to avoid breaking the tool call

            return output_str
        except Exception as e:
            # Return exception message as tool output
            return f"Error executing tool: {str(e)}"


def wrap_openmanus_tool(tool: OpenManusBaseTool) -> BaseTool:
    """Helper function to wrap an OpenManus tool."""
    return OpenManusToolWrapper(tool=tool)
