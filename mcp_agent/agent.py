from typing import List, Optional, Any
import os
from pydantic_ai import Agent, RunContext
from pydantic_ai.models.openai import OpenAIModel

def create_agent(
    model_name: str = "local-model", 
    base_url: str = "http://localhost:1234/v1", 
    api_key: str = "lm-studio", 
    toolsets: Optional[List[Any]] = None,
    system_prompt: str = "You are a helpful assistant.",
    deps_type: Optional[Any] = None
) -> Agent:
    """
    Creates a Pydantic AI Agent configured for a local LLM (LM Studio).
    """
    print(f"Initializing agent with model: {model_name} at {base_url}")
    print(f"System Prompt: {system_prompt[:50]}...")
    if toolsets:
        print(f"Toolsets provided: {len(toolsets)}")

    
    # OpenAIModel in Pydantic AI reads configuration from environment variables
    # or expects a configured provider. For simplicity with local LLMs,
    # we will set the environment variables.
    if base_url:
        os.environ["OPENAI_BASE_URL"] = base_url
    if api_key:
        os.environ["OPENAI_API_KEY"] = api_key
    
    model = OpenAIModel(model_name)
    
    agent = Agent(
        model,
        # If we have a PromptManager, we will set the system prompt dynamically or use this as base
        system_prompt=system_prompt, 
        toolsets=toolsets or [],
        deps_type=deps_type or Any 
    )

    if deps_type and getattr(deps_type, '__name__', '') == 'PromptManager':
         # Avoid circular import if possible, or assume caller passed the type
         # We'll use the type passed in.
        
        @agent.system_prompt
        async def add_dynamic_guidelines(ctx: RunContext[deps_type]) -> str:
            try:
                # Assuming ctx.deps has a 'db' and 'user_id' attribute as per PromptManager definition
                # We can't import PromptManager at top level easily if it causes cycles, 
                # but we can rely on duck typing or the fact that python handles imports well.
                # Actually, let's just use the properties.
                
                # Fetch latent/dynamic instruction
                prompt_data = await ctx.deps.db.get_latest_prompt(ctx.deps.user_id)
                
                if prompt_data and prompt_data.dynamic_guidelines:
                    return f"\n\n### Operational Guidelines (Dynamic):\n{prompt_data.dynamic_guidelines}"
                
                return ""
            except Exception as e:
                print(f"Error fetching dynamic prompt: {e}")
                return ""

        @agent.tool
        async def update_instructions(ctx: RunContext[deps_type], feedback: str) -> str:
            """
            Updates the agent's behavior/instructions based on user feedback. 
            Call this when the user explicitly changes how you should behave (e.g., "always speak German").
            """
            try:
                # 1. Get current state
                current_data = await ctx.deps.db.get_latest_prompt(ctx.deps.user_id)
                current_guidelines = current_data.dynamic_guidelines if current_data else ""
                core_persona = current_data.core_persona if current_data else system_prompt

                # 2. Run Optimizer
                # We reuse the same model config as the main agent for simplicity
                # Using a local import to avoid circular dependency issues at module level if any
                from .optimizer import create_optimizer_agent
                from .optimizer import OptimizationResult
                
                # Determine model name - robustly
                model_name = "local-model"
                if hasattr(agent.model, 'model_name'):
                     model_name = agent.model.model_name
                
                opt_agent = create_optimizer_agent(model_name=model_name, base_url=os.environ.get("OPENAI_BASE_URL"))
                
                result = await opt_agent.run(
                    f"Current Guidelines: {current_guidelines}\nFeedback: {feedback}"
                )
                
                new_guidelines = result.output.new_guidelines
                
                # 3. Save
                await ctx.deps.db.save_prompt(ctx.deps.user_id, core_persona, new_guidelines)
                
                return f"Updated instructions: {result.output.changes_made}"
            except Exception as e:
                return f"Failed to update instructions: {e}"

    return agent
