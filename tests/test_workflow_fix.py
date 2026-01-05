
import pytest
import asyncio
from unittest.mock import MagicMock, patch
from src.service.workflow_service import run_agent_workflow
from langchain_core.messages import HumanMessage

@pytest.mark.asyncio
async def test_run_agent_workflow_yields_end_of_workflow():
    # Mock the graph and its astream_events method
    mock_graph = MagicMock()
    
    # Define a generator for astream_events
    async def mock_astream_events(inputs, version):
        # Yield a start event
        yield {
            "event": "on_chain_start",
            "name": "planner",
            "data": {"input": inputs},
            "metadata": {"checkpoint_ns": "planner"}
        }
        
        # Yield a message event (simulating coordinator)
        yield {
            "event": "on_chat_model_stream",
            "name": "coordinator",
            "data": {
                "chunk": MagicMock(content="Hello", id="msg1", additional_kwargs={})
            },
            "metadata": {"checkpoint_ns": "coordinator"}
        }
        
        # Yield the final on_chain_end event with output messages
        # This simulates what the graph returns at the end
        yield {
            "event": "on_chain_end",
            "name": "LangGraph", # Or whatever name the graph has
            "data": {
                "output": {
                    "messages": [
                        HumanMessage(content="User input", name="user"),
                        HumanMessage(content="Hello", name="coordinator")
                    ]
                }
            },
            "metadata": {"checkpoint_ns": ""}
        }

    mock_graph.astream_events = mock_astream_events

    # Patch build_graph to return our mock graph
    with patch("src.service.workflow_service.graph", mock_graph):
        events = []
        async for event in run_agent_workflow([{"role": "user", "content": "User input"}]):
            events.append(event)
        
        # Check if end_of_workflow was yielded
        end_events = [e for e in events if e["event"] == "end_of_workflow"]
        assert len(end_events) == 1
        assert len(end_events[0]["data"]["messages"]) == 2
        assert end_events[0]["data"]["messages"][1]["content"] == "Hello"

if __name__ == "__main__":
    asyncio.run(test_run_agent_workflow_yields_end_of_workflow())
