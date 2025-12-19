from pydantic_ai import Agent
from pydantic import BaseModel
import asyncio
import os

# Mock model to avoid API key issues if possible, or use local
# But we just want to check API signature first.

class MyResult(BaseModel):
    summary: str

try:
    print("Attempt 1: result_type in constructor")
    agent = Agent('test', result_type=MyResult)
    print("Success: Constructor accepts result_type")
except TypeError as e:
    print(f"Failed: {e}")

try:
    print("\nAttempt 2: result_type in run")
    agent = Agent('test')
    # We can't actually run without a valid model usually, but let's see if we get the kwarg error immediately
    # or if we can inspect the method.
    import inspect
    sig = inspect.signature(agent.run)
    print(f"Agent.run signature: {sig}")
    
    # Check attributes
    print(f"Agent attributes: {dir(agent)}")
    
except Exception as e:
    print(f"Error inspecting agent: {e}")
