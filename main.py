"""
Entry point script for the LangGraph Demo.
"""

import sys
import os

# Add libs directory to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "libs"))

from src.workflow import run_agent_workflow

if __name__ == "__main__":

    if len(sys.argv) > 1:
        user_query = " ".join(sys.argv[1:])
    else:
        user_query = input("Enter your query: ")

    result = run_agent_workflow(user_input=user_query, debug=True)

    # Print the conversation history
    print("\n=== Conversation History ===")
    for message in result["messages"]:
        role = message.type
        print(f"\n[{role.upper()}]: {message.content}")
