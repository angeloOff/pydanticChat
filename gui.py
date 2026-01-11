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

import uuid

@ui.page('/')
async def main_page():
    # Enable Dark Mode
    ui.dark_mode().enable()
    
    # Session Management
    # Always force stable ID for local desktop app to ensure DB connectivity
    app.storage.user['user_id'] = "local_user"
    
    user_id = app.storage.user['user_id']
    
    # --- Sidebar (Left Drawer) ---
    with ui.left_drawer(value=True).classes('bg-slate-900 text-white border-r border-slate-700 w-72'):
        ui.label('🤖 Pydantic Chat').classes('text-xl font-bold p-4')
        ui.label(f'User: {user_id[:8]}...').classes('text-xs text-slate-500 px-4 pb-2')
        
        # Session Management Actions
        async def create_new_session_ui():
            if not PROMPT_DB: return
            # title based on timestamp or generic
            title = f"Chat {datetime.now().strftime('%H:%M')}"
            new_id = await PROMPT_DB.create_session(user_id, title)
            await load_session(new_id)
            await refresh_session_list()

        ui.button('New Chat', icon='add', on_click=create_new_session_ui).classes('mx-4 mb-4 bg-blue-600 hover:bg-blue-500 text-sm')
        
        # Session List
        ui.label('History').classes('px-4 text-xs font-bold text-slate-500 uppercase tracking-wider mb-2')
        sessions_container = ui.column().classes('w-full gap-1 px-2 mb-4 scroll-smooth')
        
        # Confirmation Dialog for Deletion
        with ui.dialog() as delete_dialog, ui.card().classes('bg-slate-800 border border-slate-700 p-6 rounded-xl w-80'):
            ui.label('Delete Session').classes('text-lg font-bold text-slate-200 mb-2')
            ui.label('Are you sure you want to delete this session? This action cannot be undone.').classes('text-sm text-slate-400 mb-6')

            with ui.row().classes('w-full justify-end gap-2'):
                ui.button('Cancel', on_click=delete_dialog.close).props('flat color=slate-400').classes('hover:bg-slate-700')
                confirm_delete_btn = ui.button('Delete', color='red').props('unelevated')

        async def confirm_delete(s_id):
            if not PROMPT_DB: return
            await PROMPT_DB.delete_session(s_id)
            await refresh_session_list()
            if app.storage.user.get('current_session_id') == s_id:
                chat_container.clear()
                app.storage.user['current_session_id'] = None
            delete_dialog.close()

        def prompt_delete(s_id):
            # Update the confirm button handler dynamically
            # Note: We need to clear the container or use a mutable approach for the handler if it changes.
            # But here we can just replace the on_click
            # Actually, modifying on_click of an existing element can be tricky in NiceGUI updates.
            # Better pattern: Re-render the buttons or use a mutable state.

            # Re-creating the buttons in the dialog is safer to ensure correct closure capture
            delete_dialog.clear()
            with delete_dialog, ui.card().classes('bg-slate-800 border border-slate-700 p-6 rounded-xl w-80'):
                ui.label('Delete Session').classes('text-lg font-bold text-slate-200 mb-2')
                ui.label('Are you sure you want to delete this session? This action cannot be undone.').classes('text-sm text-slate-400 mb-6')

                with ui.row().classes('w-full justify-end gap-2'):
                    ui.button('Cancel', on_click=delete_dialog.close).props('flat color=slate-400').classes('hover:bg-slate-700')
                    ui.button('Delete', on_click=lambda: confirm_delete(s_id), color='red').props('unelevated')

            delete_dialog.open()

        async def refresh_session_list():
            sessions_container.clear()
            if not PROMPT_DB: return
            
            sessions = await PROMPT_DB.get_sessions(user_id)
            current_id = app.storage.user.get('current_session_id')
            
            with sessions_container:
                if not sessions:
                    ui.label('No chats yet').classes('text-xs text-slate-600 px-2 italic')
                
                for s in sessions:
                    # Active state style
                    bg_class = 'bg-slate-800' if s.id == current_id else 'hover:bg-slate-800/50'
                    
                    with ui.row().classes(f'w-full items-center justify-between p-2 rounded cursor-pointer transition-colors {bg_class} group'):
                        with ui.row().classes('items-center gap-2 overflow-hidden flex-grow').on('click', lambda _, s_id=s.id: load_session(s_id)):
                            ui.icon('chat_bubble_outline', size='xs').classes('text-slate-500')
                            ui.label(s.title).classes('text-sm text-slate-300 truncate w-32')
                        
                        # Delete button (visible on hover and focus)
                        ui.button(icon='delete', on_click=lambda _, s_id=s.id: prompt_delete(s_id)).props('flat dense round size=sm aria-label="Delete session"').classes('text-red-500 opacity-0 group-hover:opacity-100 focus:opacity-100 transition-opacity')

        # Agents List
        with ui.expansion('Agents', icon='group', value=False).classes('w-full text-slate-400 text-sm'):
            with ui.column().classes('gap-1 pl-4 pb-2'):
                if not AGENTS:
                    ui.label("No agents found").classes('text-xs text-slate-500')
                for agent in AGENTS:
                    ui.button(agent, icon='person').props('flat align=left dense').classes('w-full text-slate-400 hover:text-white text-xs')

        ui.separator().classes('my-2 bg-slate-700/50')

        # Tools List
        with ui.expansion('MCP Tools', icon='extension', value=False).classes('w-full text-slate-400 text-sm'):
             with ui.column().classes('gap-2 pl-2 pb-2'):
                def toggle_tool(tool_name, value):
                    if value: ENABLED_TOOLS.add(tool_name)
                    else: ENABLED_TOOLS.discard(tool_name)
                    save_tools_state()

                # Check persistence for built-in
                if not os.path.exists(TOOLS_STATE_FILE):
                    ENABLED_TOOLS.add("read_resource")
                
                is_read_resource_enabled = "read_resource" in ENABLED_TOOLS
                with ui.row().classes('items-center gap-2'):
                    ui.switch(value=is_read_resource_enabled, on_change=lambda e: toggle_tool("read_resource", e.value)).props('dense size=sm').classes('text-green-400')
                    ui.label('read_resource').classes('text-xs text-slate-300')
                    
                if TOOLS:
                    for server, tool_list in TOOLS.items():
                        ui.label(f"{server}").classes('text-[10px] font-bold text-slate-500 mt-1 uppercase')
                        for tool in tool_list:
                             if not os.path.exists(TOOLS_STATE_FILE): ENABLED_TOOLS.add(tool)
                             is_enabled = tool in ENABLED_TOOLS
                             with ui.row().classes('items-center gap-2'):
                                sw = ui.switch(value=is_enabled, on_change=lambda e, t=tool: toggle_tool(t, e.value)).props('dense size=sm').classes('text-green-400')
                                ui.label(tool).classes('text-xs text-slate-300 break-all')
                    if not os.path.exists(TOOLS_STATE_FILE): save_tools_state()
                else:
                    ui.label("Loading...").classes('text-xs text-slate-500')

    # --- Right Drawer (Prompt Optimization) ---
    right_drawer = ui.right_drawer(value=True).classes('bg-slate-900 text-white border-l border-slate-700 p-4 w-80')
    with right_drawer:
        ui.label('⚙️ Optimization').classes('text-lg font-bold mb-4')
        
        timeline_container = ui.column().classes('w-full gap-4')
        
        async def refresh_timeline():
            timeline_container.clear()
            if not PROMPT_DB: return
            
            user_id = app.storage.user.get('user_id') or "default_user"
            history = await PROMPT_DB.get_history(user_id)
            
            with timeline_container:
                if not history:
                     ui.label("No optimization history yet.").classes('text-sm text-slate-500 italic')
                
                for item in history:
                     with ui.card().classes('w-full bg-slate-800 border border-slate-600 p-3 rounded-xl'):
                         with ui.row().classes('w-full justify-between items-center mb-2'):
                             ui.label(f"v{item.version}").classes('text-xs font-bold bg-cyan-900 text-cyan-200 px-2 py-0.5 rounded')
                             ui.label(item.created_at[:16].replace('T', ' ')).classes('text-[10px] text-slate-500')
                         
                         with ui.expansion("Guidelines", icon='description').classes('w-full text-slate-300 text-xs bg-slate-900/50 rounded'):
                             ui.markdown(item.dynamic_guidelines).classes('text-xs p-2')

        await refresh_timeline()

    # --- Chat Logic ---
    from mcp_agent.agent import create_agent
    from pydantic_ai import Agent, PartDeltaEvent, TextPartDelta, FunctionToolCallEvent, FunctionToolResultEvent, FilteredToolset, AgentRunResultEvent, RunContext
    from pydantic_ai.messages import ModelRequest, UserPromptPart, ModelResponse, TextPart
    from datetime import datetime
    
    # State for Chat
    agent_history = [] 
    generation_task = None
    
    async def load_session(session_id):
        # Update State
        app.storage.user['current_session_id'] = session_id
        await refresh_session_list() # Update UI highlight
        
        # Fetch Data
        messages = await PROMPT_DB.get_messages(session_id)
        
        # Clear UI
        chat_container.clear()
        
        # Reconstruct History & UI
        nonlocal agent_history
        agent_history = []
        
        with chat_container:
            for msg in messages:
                # 1. Update Agent History (Simplified for text-only persistence for now)
                # TODO: Store tool calls separately for full reconstruct
                if msg.role == 'user':
                    agent_history.append(ModelRequest(parts=[UserPromptPart(content=msg.content)]))
                    # Render User
                    with ui.row().classes('w-full justify-end'):
                         with ui.column().classes('items-end'):
                            with ui.card().classes('bg-blue-600 text-white p-4 rounded-3xl rounded-tr-none max-w-3xl shadow-lg'):
                                ui.markdown(msg.content).classes('text-sm')
                elif msg.role == 'model':
                     agent_history.append(ModelResponse(parts=[TextPart(content=msg.content)]))
                     # Render Model
                     with ui.row().classes('w-full justify-start'):
                         with ui.column().classes('w-full max-w-4xl gap-2'):
                             with ui.card().classes('bg-slate-800 text-slate-200 p-4 rounded-3xl rounded-tl-none shadow-lg border border-slate-700'):
                                  ui.markdown(msg.content)
            
            # Scroll to bottom
            ui.timer(0.1, lambda: chat_container.scroll_to(percent=1.0), once=True)

    async def run_generation(text_val):
        nonlocal generation_task, agent_history
        
        # Prepare Agent
        final_toolsets = []
        for server in MCP_SERVERS:
            def create_filter(srv_prefix):
                def _filter(ctx, tool_def):
                    if tool_def.name in ENABLED_TOOLS: return True
                    if srv_prefix and tool_def.name.startswith(f"{srv_prefix}_"):
                        stripped_name = tool_def.name[len(srv_prefix)+1:]
                        if stripped_name in ENABLED_TOOLS: return True
                    return False
                return _filter
            final_toolsets.append(FilteredToolset(server, create_filter(server.tool_prefix)))

        try:
             model_name = "local-model" 
             user_id = app.storage.user.get('user_id') or "default_user"
             
             prompt_manager = PromptManager(user_id=user_id, db=PROMPT_DB)
             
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
             
             if "read_resource" in ENABLED_TOOLS:
                 @agent.tool
                 async def read_resource(ctx: RunContext, uri: str) -> str:
                     errors = []
                     for server in MCP_SERVERS:
                         try:
                             content = await server.read_resource(uri)
                             if content: return str(content)
                         except Exception as e:
                             errors.append(f"{server.tool_prefix}: {e}")
                             continue
                     return f"Resource not found: {uri}. Errors: {'; '.join(errors)}"
             
             # UI Containers
             with chat_container:
                 with ui.row().classes('w-full justify-start'):
                     bot_column = ui.column().classes('w-full max-w-4xl gap-2')
             
             # State Reset
             current_markdown = None 
             current_text_buffer = ""
             active_tool_calls = {}
             is_thinking = False
             current_think_ui = None
             current_think_markdown = None
             think_buffer = ""
             full_final_response = "" # Accumulate for DB

             async for event in agent.run_stream_events(text_val, message_history=agent_history, deps=prompt_manager):
                 chat_container.scroll_to(percent=1.0)
                 
                 chunk_content = ""
                 if hasattr(event, 'part') and hasattr(event.part, 'content') and isinstance(event.part.content, str):
                     chunk_content = event.part.content
                 elif isinstance(event, PartDeltaEvent) and isinstance(event.delta, TextPartDelta):
                     chunk_content = event.delta.content_delta
                 
                 if chunk_content:
                     # Parse <think> tags
                     if '<think>' in chunk_content and not is_thinking:
                         pre, post = chunk_content.split('<think>', 1)
                         if pre: 
                             current_text_buffer += pre
                             full_final_response += pre
                             if current_markdown: current_markdown.set_content(current_text_buffer)
                             else: 
                                  with bot_column: 
                                      with ui.card().classes('bg-slate-800 text-slate-200 p-4 rounded-3xl rounded-tl-none shadow-lg border border-slate-700'): 
                                          current_markdown = ui.markdown(current_text_buffer)
                         is_thinking = True
                         chunk_content = post
                         
                         with bot_column:
                             with ui.card().classes('w-full bg-slate-900/50 border border-cyan-900/30 p-0 mb-2 rounded-2xl overflow-hidden animate-pulse') as think_card:
                                 ui.label('🧬 Reasoning Process').classes('text-[10px] font-bold text-cyan-500 uppercase tracking-widest px-4 py-2 bg-slate-900/80 w-full border-b border-cyan-900/30')
                                 current_think_ui = ui.scroll_area().classes('w-full h-40 px-4 py-3')
                                 with current_think_ui:
                                     current_think_markdown = ui.markdown("").classes('text-xs text-slate-400 italic font-mono leading-relaxed')
 
                     if '</think>' in chunk_content and is_thinking:
                         pre, post = chunk_content.split('</think>', 1)
                         if pre:
                             think_buffer += pre
                             if current_think_markdown: 
                                 current_think_markdown.set_content(think_buffer)
                                 current_think_ui.scroll_to(percent=1.0)
                         is_thinking = False
                         chunk_content = post
                         current_text_buffer = "" 
                         current_markdown = None 
                     
                     if is_thinking:
                         think_buffer += chunk_content
                         if current_think_markdown: 
                             current_think_markdown.set_content(think_buffer)
                             current_think_ui.scroll_to(percent=1.0)
                     else:
                         current_text_buffer += chunk_content
                         full_final_response += chunk_content
                         if current_markdown is None:
                             if len(current_text_buffer) > 0:
                                 with bot_column:
                                     with ui.card().classes('bg-slate-800 text-slate-200 p-4 rounded-3xl rounded-tl-none shadow-lg border border-slate-700'):
                                         current_markdown = ui.markdown(current_text_buffer)
                         else:
                             current_markdown.set_content(current_text_buffer)
 
                 elif isinstance(event, FunctionToolCallEvent):
                     current_markdown = None 
                     current_text_buffer = ""
                     call_id = event.part.tool_call_id
                     args_display = event.part.args if isinstance(event.part.args, str) else json.dumps(event.part.args, indent=2)
 
                     with bot_column:
                         with ui.expansion(f"🛠️ {event.part.tool_name}", icon='build').classes('w-full bg-slate-900 border border-slate-700 rounded-xl text-cyan-400 font-mono text-sm shadow-sm group') as expansion:
                             active_tool_calls[call_id] = expansion
                             ui.label('Arguments').classes('text-slate-500 text-[10px] font-bold uppercase tracking-widest mt-2 px-2')
                             ui.code(args_display, language='json').classes('bg-transparent text-xs text-slate-400 p-2')
                             ui.label('Result').classes('text-slate-500 text-[10px] font-bold uppercase tracking-widest mt-2 px-2')
                             result_ui = ui.markdown('_Running..._').classes('text-xs text-yellow-500/80 px-2 pb-2')
                             expansion.result_ui = result_ui
                        
                 elif isinstance(event, FunctionToolResultEvent):
                     result = event.result.content if event.result else "No result"
                     if event.tool_call_id in active_tool_calls:
                         expansion = active_tool_calls[event.tool_call_id]
                         content_str = (json.dumps(json.loads(result), indent=2) if isinstance(result, str) and result.strip().startswith('{') else str(result))
                         if hasattr(expansion, 'result_ui'):
                             expansion.result_ui.set_content(f"```text\n{content_str}\n```")
                             expansion.result_ui.classes(remove='text-yellow-500/80', add='text-green-400/80')
                         expansion.props("header-class='text-green-400'")
                         current_markdown = None
 
                 elif isinstance(event, AgentRunResultEvent):
                      agent_history = event.result.all_messages()
              
             if current_markdown is None and current_text_buffer:
                  with bot_column:
                      with ui.card().classes('bg-slate-800 text-slate-200 p-4 rounded-3xl rounded-tl-none shadow-lg border border-slate-700'):
                          current_markdown = ui.markdown(current_text_buffer)

             await refresh_timeline()
             
             # Save Final Response to DB
             session_id = app.storage.user.get('current_session_id')
             if session_id and full_final_response:
                  await PROMPT_DB.save_message(session_id, 'model', full_final_response)
 
        except asyncio.CancelledError:
            ui.notify('Generation stopped by user', type='warning')
        except Exception as e:
            with chat_container:
                with ui.chat_message(name='System', stamp='now'):
                     ui.label(f"Error: {e}").classes('text-red-500')
        finally:
             generation_task = None
             send_btn.set_visibility(True)
             stop_btn.set_visibility(False)
             chat_container.scroll_to(percent=1.0)
 
    async def start_chat():
        val = text.value
        if not val: return
        text.value = ''
        
        # Ensure Session Exists
        session_id = app.storage.user.get('current_session_id')
        if not session_id:
            # Create new session automatically on first message
            title = val[:30] + "..." if len(val) > 30 else val
            session_id = await PROMPT_DB.create_session(app.storage.user['user_id'], title)
            app.storage.user['current_session_id'] = session_id
            await refresh_session_list()
            
        # UI: User Message
        with chat_container:
            with ui.row().classes('w-full justify-end'):
                 with ui.column().classes('items-end'):
                    with ui.card().classes('bg-blue-600 text-white p-4 rounded-3xl rounded-tr-none max-w-3xl shadow-lg'):
                        ui.markdown(val).classes('text-sm')
        
        # Save User Message to DB
        await PROMPT_DB.save_message(session_id, 'user', val)
        
        nonlocal generation_task
        send_btn.set_visibility(False)
        stop_btn.set_visibility(True)
        generation_task = asyncio.create_task(run_generation(val))
 
    async def stop_chat():
        nonlocal generation_task
        if generation_task:
            generation_task.cancel()
            generation_task = None
            ui.notify("Stopping...", type='info')
            
    # Load initial sessions on startup (client-side)
    ui.timer(0.1, refresh_session_list, once=True)
    
    # Reload last active session if exists
    async def init_last_session():
        last_id = app.storage.user.get('current_session_id')
        if last_id:
             await load_session(last_id)
    ui.timer(0.2, init_last_session, once=True)

    # --- Main Content (Chat) ---
    with ui.column().classes('w-full h-screen p-0 m-0 bg-slate-950'): 
        # Header 
        with ui.row().classes('w-full px-6 py-4 border-b border-slate-800 items-center justify-between bg-slate-900/80 backdrop-blur-md sticky top-0 z-50'):
            with ui.row().classes('items-center gap-3'):
                ui.icon('smart_toy', size='sm').classes('text-cyan-400')
                ui.label('Pydantic Agent').classes('text-base font-bold text-slate-200 tracking-wide')
            
            with ui.row().classes('items-center gap-2'):
                 model_select = ui.select(['gpt-4o', 'local-model'], value='local-model').props('dense options-dense outlined rounded behavior=menu').classes('w-48 text-slate-300')
                 ui.button(icon='tune', on_click=lambda: right_drawer.toggle()).props('flat round color=slate-400 aria-label="Toggle settings"').classes('hover:bg-slate-800')

        # Chat History 
        chat_container = ui.scroll_area().classes('flex-grow w-full px-4 py-6 gap-6 bg-slate-950')
        with chat_container:
            with ui.row().classes('w-full justify-start'):
                 with ui.column().classes('w-full max-w-4xl gap-1'):
                     with ui.card().classes('bg-slate-800 text-slate-200 p-4 rounded-3xl rounded-tl-none shadow-lg border border-slate-700'):
                         ui.markdown('Hello! How can I help you today?').classes('text-sm')

        # Footer (Input)
        with ui.row().classes('w-full px-6 py-4 bg-slate-900 border-t border-slate-800 items-center gap-4'):
            text = ui.textarea(placeholder='Type a message...').props('rows=1 rounded outlined input-class=text-slate-300 bg-color=slate-800/50 standout autogrow').classes('flex-grow text-base').on('keydown.enter.prevent', start_chat)
            
            with ui.row().classes('relative'):
                send_btn = ui.button(icon='send', on_click=start_chat).props('round glossy color=cyan size=lg aria-label="Send message"').classes('shadow-lg hover:shadow-cyan-500/20 transition-all')
                stop_btn = ui.button(icon='stop', on_click=stop_chat).props('round glossy color=red size=lg aria-label="Stop generation"').classes('shadow-lg hover:shadow-red-500/20 transition-all').style('display: none') # Initially hidden via style or visibility prop
                # Use set_visibility in Logic

            # Initial Visibility Set (Redundant but safe)
            stop_btn.set_visibility(False)

if __name__ in {"__main__", "__mp_main__"}:
    ui.run(title="Pydantic Chat", dark=True, port=8000, storage_secret='secure-secret-key-123')
