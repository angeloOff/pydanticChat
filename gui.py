from nicegui import ui, app
import asyncio
import json
import os
from dotenv import load_dotenv
from contextlib import AsyncExitStack
from pydantic_ai.mcp import MCPServerStdio, MCPServerSSE
from mcp_agent.prompt_db import PromptDatabase
from mcp_agent.prompt_manager import PromptManager

load_dotenv()


# Global State
AGENTS = []
MCP_SERVERS = []
TOOLS = {} # ServerName -> [ToolName]
ENABLED_TOOLS = set()
PROMPT_DB: PromptDatabase = None
SERVER_EXIT_STACK: AsyncExitStack = None

# Add robustness against connection drops
async def safe_read_resource(server, uri):
    try:
        return await server.read_resource(uri)
    except Exception as e:
        print(f"Error reading resource from {server.tool_prefix}: {e}")
        return None

AGENTS_FILE = "agents.json"
MCP_CONFIG_FILE = "mcp_config.json"
DEBUG_LOG_FILE = "debug.log"
TOOLS_STATE_FILE = "tools_state.json"

def clear_debug_log():
    if os.path.exists(DEBUG_LOG_FILE):
        os.remove(DEBUG_LOG_FILE)

def load_tools_state():
    global ENABLED_TOOLS
    if os.path.exists(TOOLS_STATE_FILE):
        try:
            with open(TOOLS_STATE_FILE, "r") as f:
                saved_tools = json.load(f)
                # Convert list back to set
                ENABLED_TOOLS = set(saved_tools)
        except Exception as e:
            print(f"Error loading tools state: {e}")

def save_tools_state():
    global ENABLED_TOOLS
    try:
        with open(TOOLS_STATE_FILE, "w") as f:
             # Convert set to list for JSON serialization
            json.dump(list(ENABLED_TOOLS), f)
    except Exception as e:
        print(f"Error saving tools state: {e}")

def load_agents():
    global AGENTS
    if os.path.exists(AGENTS_FILE):
        try:
            with open(AGENTS_FILE, "r") as f:
                data = json.load(f)
                AGENTS = [a["name"] for a in data]
        except Exception as e:
            print(f"Error loading agents: {e}")
            AGENTS = ["Default Assistant"]
    else:
        AGENTS = ["Default Assistant"]

async def init_mcp_servers():
    global MCP_SERVERS, TOOLS, SERVER_EXIT_STACK
    MCP_SERVERS = []
    TOOLS = {}
    SERVER_EXIT_STACK = AsyncExitStack()
    
    if os.path.exists(MCP_CONFIG_FILE):
        try:
             with open(MCP_CONFIG_FILE) as f:
                 data = json.load(f)
                 for name, cfg in data.get("mcpServers", {}).items():
                     if "url" in cfg:
                         server = MCPServerSSE(url=cfg["url"], tool_prefix=name)
                     elif "command" in cfg:
                         server = MCPServerStdio(command=cfg["command"], args=cfg["args"], env=cfg.get("env"), tool_prefix=name)
                     else:
                         continue
                     MCP_SERVERS.append(server)
                     TOOLS[name] = [] # Init entry
        except Exception as e:
             ui.notify(f"Error loading MCP config: {e}", type='negative')

    # Connect and fetch tools
    for server in MCP_SERVERS:
        try:
             # Keep connection open for the lifetime of the app
             await SERVER_EXIT_STACK.enter_async_context(server)
             
             tools = await server.list_tools()
             prefix = server.tool_prefix or "default"
             tool_names = [t.name for t in tools]
             TOOLS[prefix] = tool_names
        except Exception as e:
             print(f"Failed to connect to {server.tool_prefix}: {e}")
             ui.notify(f"Failed to connect to {server.tool_prefix}", type='warning')

async def close_mcp_servers():
     if SERVER_EXIT_STACK:
         await SERVER_EXIT_STACK.aclose()

async def init_prompt_db():
    global PROMPT_DB
    PROMPT_DB = PromptDatabase()
    await PROMPT_DB.init_db()

app.on_startup(load_agents)
app.on_startup(init_mcp_servers)
app.on_startup(init_prompt_db)
app.on_startup(clear_debug_log)
app.on_startup(load_tools_state)
app.on_shutdown(close_mcp_servers)

@ui.page('/')
async def main_page():
    # Enable Dark Mode
    ui.dark_mode().enable()
    
    # --- Sidebar (Left Drawer) ---
    with ui.left_drawer(value=True).classes('bg-slate-900 text-white border-r border-slate-700'):
        ui.label('🤖 Pydantic Chat').classes('text-xl font-bold p-4')
        
        # New Chat Button
        ui.button('New Chat', icon='add').classes('w-full mb-4 bg-blue-600 hover:bg-blue-500')
        
        # Agents List
        with ui.expansion('Agents', icon='group', value=True).classes('w-full text-slate-200'):
            with ui.column().classes('gap-1 pl-4'):
                if not AGENTS:
                    ui.label("No agents found").classes('text-sm text-slate-500')
                for agent in AGENTS:
                    ui.button(agent, icon='person').props('flat align=left').classes('w-full text-slate-300 hover:text-white')

        ui.separator().classes('my-2 bg-slate-700')

        # Tools List
        # Note: TOOLS population is async on startup. 
        # Ideally we wrap this in a refreshable, but for simplicity assuming startup finishes first.
        with ui.expansion('MCP Tools', icon='extension', value=True).classes('w-full text-slate-200'):
             with ui.column().classes('gap-2 pl-2'):
                # Bind Switch Logic
                def toggle_tool(tool_name, value):
                    if value:
                        ENABLED_TOOLS.add(tool_name)
                    else:
                        ENABLED_TOOLS.discard(tool_name)
                    save_tools_state()

                # Built-in
                ui.label("🔌 Built-in").classes('text-xs font-bold text-slate-400 mt-2')
                
                # Check persistence for built-in
                if not os.path.exists(TOOLS_STATE_FILE):
                    # Default enable
                    ENABLED_TOOLS.add("read_resource")
                
                is_read_resource_enabled = "read_resource" in ENABLED_TOOLS
                
                with ui.row().classes('items-center gap-2'):
                    ui.switch(value=is_read_resource_enabled, on_change=lambda e: toggle_tool("read_resource", e.value)).props('dense').classes('text-green-400')
                    ui.label('read_resource').classes('text-sm text-slate-300')
                    
                # Dynamic Logic
                # Use a container to populate later if empty?
                tools_container = ui.column().classes('w-full')
                
                if TOOLS:
                    for server, tool_list in TOOLS.items():
                        ui.label(f"🔌 {server}").classes('text-xs font-bold text-slate-400 mt-2')
                        for tool in tool_list:
                             # Default enabled logic
                             if not os.path.exists(TOOLS_STATE_FILE):
                                 # No state file -> Default Enable and add to set
                                 ENABLED_TOOLS.add(tool)

                             is_enabled = tool in ENABLED_TOOLS
                             
                             with ui.row().classes('items-center gap-2'):
                                sw = ui.switch(value=is_enabled, on_change=lambda e, t=tool: toggle_tool(t, e.value)).props('dense').classes('text-green-400')
                                ui.label(tool).classes('text-sm text-slate-300')
                    
                    # Save the initial state if we just defaulted everything to True
                    if not os.path.exists(TOOLS_STATE_FILE):
                        save_tools_state()
                else:
                    ui.label("Loading/No tools...").classes('text-xs text-slate-500')


    # --- Right Drawer (Prompt Optimization) ---
    with ui.right_drawer(value=True).classes('bg-slate-900 text-white border-l border-slate-700 p-4'):
        ui.label('⚙️ Optimization').classes('text-lg font-bold mb-4')
        
        timeline_container = ui.column().classes('w-full gap-4')
        
        async def refresh_timeline():
            timeline_container.clear()
            if not PROMPT_DB:
                with timeline_container:
                     ui.label("DB not initialized").classes('text-xs text-slate-500')
                return
            
            # Using fixed user_id for demo. In prod: session ID
            user_id = "test_user_1" 
            history = await PROMPT_DB.get_history(user_id)
            
            with timeline_container:
                if not history:
                     ui.label("No optimization history yet.").classes('text-sm text-slate-500 italic')
                
                for item in history:
                     with ui.card().classes('w-full bg-slate-800 border border-slate-600 p-2'):
                         with ui.row().classes('w-full justify-between items-center mb-1'):
                             ui.label(f"v{item.version}").classes('text-xs font-bold bg-cyan-900 text-cyan-200 px-2 rounded')
                             ui.label(item.created_at[:16].replace('T', ' ')).classes('text-[10px] text-slate-500')
                         
                         with ui.expansion("Guidelines", icon='description').classes('w-full text-slate-300 text-xs bg-slate-900 rounded'):
                             ui.markdown(item.dynamic_guidelines).classes('text-xs p-2')

        # Initial refresh
        await refresh_timeline()

    # --- Chat Logic ---
    from mcp_agent.agent import create_agent
    from pydantic_ai import Agent, PartDeltaEvent, TextPartDelta, FunctionToolCallEvent, FunctionToolResultEvent, FilteredToolset, AgentRunResultEvent, RunContext
    
    # State for Chat
    chat_history_state = [] 
    agent_history = [] 

    async def send_message():
        val = text.value
        if not val:
            return
        
        text.value = ''
        
        # UI: User Message
        with chat_container:
            with ui.row().classes('w-full justify-end'):
                 with ui.card().classes('bg-slate-700 text-white p-3 rounded-lg max-w-3xl'):
                     ui.markdown(val)
        
        # Prepare Agent
        final_toolsets = []
        
        for server in MCP_SERVERS:
            # Create a closure to capture the specific server's prefix
            def create_filter(srv_prefix):
                def _filter(ctx, tool_def):
                    # 1. Check exact match (unlikely if prefixed)
                    if tool_def.name in ENABLED_TOOLS:
                        return True
                    
                    # 2. Check match with prefix stripped
                    if srv_prefix and tool_def.name.startswith(f"{srv_prefix}_"):
                        stripped_name = tool_def.name[len(srv_prefix)+1:]
                        if stripped_name in ENABLED_TOOLS:
                            return True
                    
                    print(f"DEBUG: Tool filtered out: {tool_def.name} (Prefix: {srv_prefix})")
                    return False
                return _filter

            print(f"DEBUG: Adding filtered toolset for {server.tool_prefix}")
            final_toolsets.append(FilteredToolset(server, create_filter(server.tool_prefix)))

        try:
             model_name = "local-model" 
             
             # Create PromptManager linked to the same DB
             # Using fixed user_id matching timeline
             prompt_manager = PromptManager(
                user_id="test_user_1",
                db=PROMPT_DB
             )
             
             agent = create_agent(
                model_name=model_name,
                system_prompt=(
                    "You are a helpful assistant tailored for this user. "
                    "You possess a unique capability: you can permanently update your own behavior and LONG-TERM MEMORY based on user interactions using the `update_instructions` tool. "
                    "LISTEN CAREFULLY to the user. "
                    "1. BEHAVIOR: If the user explicitly asks you to change how you behave (e.g., 'always speak German', 'be concise'), use `update_instructions`. "
                    "2. KNOWLEDGE & CONTEXT: If the user explains concepts, project details, or world knowledge ('Context: X is related to Y', 'Fact: Using Library Z'), you MUST use `update_instructions` to save this to your long-term memory. "
                    "Do not just acknowledge the request verbally; EXECUTE the tool to persist it. "
                    "\n\n"
                    "STANDARD RULES:\n"
                    "- When listing tools, enclose the exact tool name in backticks (e.g., `tool_name`).\n"
                    "- Do not use markdown formatting within the tool name itself.\n"
                    "- Use standard markdown bullets for lists."
                ),
                base_url=os.environ.get("LLM_BASE_URL", "http://localhost:1234/v1"),
                toolsets=final_toolsets,
                deps_type=PromptManager
            )
             
             # Register read_resource if enabled
             # Register read_resource if enabled
             if "read_resource" in ENABLED_TOOLS:
                 @agent.tool
                 async def read_resource(ctx: RunContext, uri: str) -> str:
                     """
                     Read a resource from a connected MCP server.
                     Args:
                         uri: The URI of the resource to read (e.g., mcp://...)
                     """
                     # Access global MCP_SERVERS
                     errors = []
                     for server in MCP_SERVERS:
                         try:
                             content = await server.read_resource(uri)
                             if content:
                                 return str(content)
                         except Exception as e:
                             errors.append(f"{server.tool_prefix}: {e}")
                             continue
                     return f"Resource not found: {uri}. Errors: {'; '.join(errors)}"
             
             # UI: Bot Message Container
             with chat_container:
                 with ui.row().classes('w-full justify-start'):
                     # Column to hold the sequence of Text -> Tool -> Text
                     bot_column = ui.column().classes('w-full max-w-4xl gap-1')
             
             nonlocal agent_history 
             
             # State for chronological rendering
             # State for chronological rendering
             current_markdown = None 
             current_text_buffer = ""
             active_tool_calls = {}

             # Think Block State
             is_thinking = False
             current_think_ui = None
             current_think_markdown = None
             think_buffer = ""

             # Pass prompt_manager as deps
             async for event in agent.run_stream_events(val, message_history=agent_history, deps=prompt_manager):
                 # Auto-scroll main container
                 chat_container.scroll_to(percent=1.0)
                 
                 # Handle PartStartEvent which may contain the first chunk (e.g. "Ich")
                 if hasattr(event, 'part') and hasattr(event.part, 'content') and isinstance(event.part.content, str):
                     # Process this like a delta
                     content = event.part.content
                     if content:
                         # We need to process content for tags
                         # Simple state machine approach
                         # Note: This handles distinct tags. Split tags across chunks might be rare but possible.
                         # For robustness, we'd need a buffer. For now, assuming standard tokenization.
                         
                         parts = []
                         # Splitting logic
                         # Case 1: Enter thinking
                         if '<think>' in content and not is_thinking:
                             pre, post = content.split('<think>', 1)
                             if pre: 
                                 current_text_buffer += pre
                                 # Update normal text UI
                                 if current_markdown: current_markdown.set_content(current_text_buffer)
                                 else: 
                                      with bot_column: current_markdown = ui.markdown(current_text_buffer).classes('text-slate-300')
                             
                             is_thinking = True
                             content = post # Process rest as thinking
                             
                             # Create Think UI
                             with bot_column:
                                 with ui.card().classes('w-full bg-slate-800 border border-slate-600 p-0 mb-2 rounded-xl overflow-hidden') as think_card:
                                     ui.label('💭 Reasoning Process').classes('text-[10px] font-bold text-slate-500 uppercase tracking-widest px-3 py-1 bg-slate-900 w-full')
                                     current_think_ui = ui.scroll_area().classes('w-full h-32 px-3 py-2 bg-slate-800/50')
                                     with current_think_ui:
                                         current_think_markdown = ui.markdown("").classes('text-xs text-slate-400 italic font-mono leading-relaxed')
                         
                         # Case 2: Exit thinking
                         if '</think>' in content and is_thinking:
                             pre, post = content.split('</think>', 1)
                             if pre:
                                 think_buffer += pre
                                 if current_think_markdown: 
                                     current_think_markdown.set_content(think_buffer)
                                     current_think_ui.scroll_to(percent=1.0)
                             
                             is_thinking = False
                             content = post # Process rest as normal text
                             current_text_buffer = "" # Reset for new text block
                             current_markdown = None # Start new markdown block
                         
                         # Append content to appropriate buffer
                         if is_thinking:
                             think_buffer += content
                             if current_think_markdown: 
                                 current_think_markdown.set_content(think_buffer)
                                 current_think_ui.scroll_to(percent=1.0)
                         else:
                             current_text_buffer += content
                             if current_markdown is None:
                                  if len(current_text_buffer) > 0: # render immediately if we have buffer
                                      with bot_column:
                                          current_markdown = ui.markdown(current_text_buffer).classes('text-slate-300')
                             else:
                                  current_markdown.set_content(current_text_buffer)

                 
                 if isinstance(event, PartDeltaEvent) and isinstance(event.delta, TextPartDelta):
                     content = event.delta.content_delta
                     
                     # REPEAT LOGIC (Refactoring to function would be cleaner, but inline for now to avoid scope issues)
                     # Case 1: Enter thinking
                     if '<think>' in content and not is_thinking:
                         pre, post = content.split('<think>', 1)
                         if pre: 
                             current_text_buffer += pre
                             if current_markdown: current_markdown.set_content(current_text_buffer)
                             else: 
                                  with bot_column: current_markdown = ui.markdown(current_text_buffer).classes('text-slate-300')
                                  
                         is_thinking = True
                         content = post
                         
                         # Break current text stream if any
                         current_text_buffer = ""
                         current_markdown = None

                         # Create Think UI
                         with bot_column:
                             with ui.card().classes('w-full bg-slate-800 border border-slate-600 p-0 mb-2 rounded-xl overflow-hidden') as think_card:
                                 ui.label('💭 Reasoning Process').classes('text-[10px] font-bold text-slate-500 uppercase tracking-widest px-3 py-1 bg-slate-900 w-full')
                                 current_think_ui = ui.scroll_area().classes('w-full h-32 px-3 py-2 bg-slate-800/50')
                                 with current_think_ui:
                                     current_think_markdown = ui.markdown("").classes('text-xs text-slate-400 italic font-mono leading-relaxed')

                     # Case 2: Exit thinking
                     if '</think>' in content and is_thinking:
                         pre, post = content.split('</think>', 1)
                         if pre:
                             think_buffer += pre
                             if current_think_markdown: 
                                 current_think_markdown.set_content(think_buffer)
                                 current_think_ui.scroll_to(percent=1.0)
                         
                         is_thinking = False
                         content = post
                         current_text_buffer = "" 
                         current_markdown = None # Start new text block
                     
                     # Append
                     if is_thinking:
                         think_buffer += content
                         if current_think_markdown: 
                             current_think_markdown.set_content(think_buffer)
                             current_think_ui.scroll_to(percent=1.0)
                     else:
                         current_text_buffer += content
                         
                         if current_markdown is None:
                             if len(current_text_buffer) > 20: 
                                 with bot_column:
                                     current_markdown = ui.markdown(current_text_buffer).classes('text-slate-300')
                         else:
                             current_markdown.set_content(current_text_buffer)
                     
                 elif isinstance(event, FunctionToolCallEvent):
                     # Tool Call: Break the current text block
                     current_markdown = None 
                     current_text_buffer = ""
                     
                     call_id = event.part.tool_call_id
                     name = event.part.tool_name
                     args = event.part.args
                     
                     if isinstance(args, str):
                         args_display = args
                     else:
                         args_display = json.dumps(args, indent=2)

                     with bot_column:
                         # Render Tool Block immediately below previous text
                         with ui.expansion(f"🛠️ {name}", icon='code').classes('w-full bg-slate-900 border border-slate-700 rounded text-cyan-400 font-mono text-sm') as expansion:
                             active_tool_calls[call_id] = expansion
                             ui.label('Arguments:').classes('text-slate-500 text-xs font-bold mt-1')
                             ui.code(args_display, language='json').classes('bg-transparent text-xs text-slate-400 p-0')
                             
                             ui.label('Result:').classes('text-slate-500 text-xs font-bold mt-2')
                             result_ui = ui.markdown('*Waiting...*').classes('text-xs text-slate-400')
                             expansion.result_ui = result_ui
                        
                 elif isinstance(event, FunctionToolResultEvent):
                     call_id = event.tool_call_id
                     result = event.result.content if event.result else "No result"
                     
                     if call_id in active_tool_calls:
                         expansion = active_tool_calls[call_id]
                         if hasattr(expansion, 'result_ui'):
                             try:
                                 if isinstance(result, str):
                                     parsed = json.loads(result)
                                     expansion.result_ui.set_content(f"```json\n{json.dumps(parsed, indent=2)}\n```")
                                 else:
                                     expansion.result_ui.set_content(f"```text\n{result}\n```")
                             except:
                                 expansion.result_ui.set_content(f"```text\n{result}\n```")
                         
                         expansion.props("header-class='text-green-400'")
                         
                         # After tool result, ensure next text creates a NEW block
                         current_markdown = None

                 elif isinstance(event, AgentRunResultEvent):
                      agent_history = event.result.all_messages()
 

             # Flush any remaining buffer if it was too short to trigger creation
             if current_markdown is None and current_text_buffer:
                  with bot_column:
                      current_markdown = ui.markdown(current_text_buffer).classes('text-slate-300')

             # Refresh the timeline to show any updates
             await refresh_timeline()

        except Exception as e:
            with chat_container:
                with ui.chat_message(name='System', stamp='now'):
                    ui.label(f"Error: {e}").classes('text-red-500')
        
        chat_container.scroll_to(percent=1.0)

    # --- Main Content (Chat) ---
    with ui.column().classes('w-full h-screen p-0 m-0 bg-slate-950'): # Darker background
        # Header (Minimal)
        with ui.row().classes('w-full p-3 border-b border-slate-800 items-center justify-between bg-slate-900'):
            ui.label('Chat').classes('text-sm font-bold text-slate-400 uppercase tracking-wider')
            model_select = ui.select(['gpt-4o', 'local-model'], value='local-model').props('dense options-dense outlined').classes('w-40 text-slate-300')

        # Chat History (Scrollable)
        chat_container = ui.scroll_area().classes('flex-grow w-full p-4 gap-4')
        with chat_container:
            # Initial Greeting (Card style)
            with ui.row().classes('w-full justify-start'):
                 with ui.column().classes('w-full max-w-4xl gap-1'):
                     ui.markdown('Hello! How can I help you today?').classes('text-slate-300')

        # Footer (Input)
        with ui.row().classes('w-full p-4 bg-slate-900 border-t border-slate-800 items-center gap-2'):
            # Input matching the dark theme better
            text = ui.textarea(placeholder='Type a message...').props('rows=1 rounded outlined input-class=text-slate-300 bg-color=slate-800').classes('flex-grow').on('keydown.enter.prevent', send_message)
            ui.button(icon='send', on_click=send_message).props('round flat color=cyan')

ui.run(title="Pydantic Chat", dark=True, port=8000)
