Initializing...

Found daily tasks...

Preparing briefing...

4 pending task(s) found.

Good afternoon, Raphael. I've got today's news and tech deals ready for you, and I'm also set to clean up your browsers — closing everything but Kiro and me, then backing up profiles, bookmarks, and history across Chrome, Edge, and Firefox. Where would you like to start?

Ready.

i want to test your tools can you lsit them all


⚡ Ran 1 step [Show Details ▼]
Here is a complete list of all available tools, grouped by capability area:
Raphael — Native Desktop Tools (8)


Tool
Purpose
desktop_snapshot_v2
Full desktop/window/system snapshot
get_active_window_info
Details of the currently focused window
desktop_processes
List running Windows processes
desktop_system_info
OS, RAM, disk, system specs
desktop_network
Network state
desktop_taskbar
Taskbar state
desktop_tray
System tray icons
capture_screen
Screenshot of the desktop
launch_app
Open an application or URL
open_url
Open a web link in default browser
ui_click
Click a UI element
ui_type_text
Type text into a field
ui_press_key
Press a single key
ui_hotkey
Press a key combination
ui_focus_window
Bring a window to the foreground
ui_enum_windows
Enumerate all open windows
ui_close_window
Close a window (WM_CLOSE)
read_clipboard / copy_to_clipboard
Clipboard read/write
get_clipboard_files
Files currently on clipboard
get_system_volume / set_system_volume
Master volume control
tts_list_voices / tts_set_voice
Text-to-speech voice management
play_audio_file / stop_audio
Audio playback
power_sleep / power_hibernate / power_lock / power_shutdown / power_reboot
System power actions
service_list / service_start / service_stop
Windows services
process_kill / process_wait
Process control




 


MWS Servers — 15 Servers, ~187 Tools


Server
Tools
Description
arch
5
Architecture blueprints, ERD diagrams, trace/impact/audit
db
37
Database connections, cross-schema queries
excel
45
Pandas queries, OpenPyXL bulk write, table/structure mutations
excel-db
11
DB↔Excel streaming, SQL joins, reconciliation
explorer
16
Directory trees, .gitignore, grep, fuzzy search, AST outline
git
46
Git init/branching/commits, diffs, conflicts, GitHub PR checks
hostinger-agency-hosting
Foreign
Hostinger agency hosting
hostinger-dns
Foreign
Hostinger DNS management
hostinger-domains
Foreign
Hostinger domain management
hostinger-hosting
Foreign
Hostinger hosting management
rag
11
Web crawling, repo indexing, hybrid search, knowledge chunks
ssh
34
Multi-host SSH, PTY shells, background jobs, docker/systemd
terminal
6
Terminal sessions, workspace aliases
tsc
12
TypeScript compiler watchers, project config, error cache
word
20
Word document formatting, typography, layout, images


Total tool count: ~187+ across 15 servers.
How to use them
•  Discovery: mcp_mws_search_tools(query="...") finds tools by keyword.
•  Schema: mcp_mws_describe_tool(name="tool_name") shows parameters.
•  Execution: mcp_mws_call_tool(name="tool_name", arguments={...}) runs them.
Would you like me to search for a specific tool category (e.g., spreadsheets, Git, databases), or run a quick functional test on one of them?

[Memory Agent] Memory optimization in progress...

test desktop_taskbar


⚡ Ran 1 step [Show Details ▼]
desktop_taskbar test — completed successfully.
Running taskbar apps (12):


#
App
Window Title
PID
Notes
1
python.exe
Raphael
37024
foreground, protected
2
WindowsTerminal.exe
C:\WINDOWS\system32\cmd.exe - python main.py
36172

3
Antigravity IDE.exe
raphael - Antigravity IDE - architecture.md
24380

4
msedge.exe
Greeting response (2) and 2 more pages - Microsoft Edge
37428

5
Antigravity.exe
Raphael Code Audit Findin…
30088

6
claude.exe
Greeting — Claude
35996

7
Notepad.exe
*1. Context reduction… - Notepad
44684

8
copilotapp.exe
Copilot
19108

9
SystemSettings.exe
Settings
17544

10
ApplicationFrameHost.exe
Settings
1684

11
TextInputHost.exe
Windows Input Experience
13800

12
explorer.exe
Program Manager
9152
protected


Pinned / running items (3):
•  App:MSEdge._pin_gaihoddobamgfkjilbnklgjcgo
•  Claude
•  Microsoft Edge
The tool is functioning correctly — it enumerates taskbar buttons, identifies foreground and protected windows, and lists pinned items.

try to close claude and notepad remve them from taskbar


⚡ Ran 3 steps [Show Details ▼]
Request budget exceeded (took >30s or >4096 tokens). Stopped execution safely.


C:\Users\admin>e:

E:\>cd mohan

E:\mohan>cd raphael

E:\mohan\raphael>python main.py
12:52:16 [INFO] orchestrator.plugin: [phase=user] Plugin registered: tool_logger
12:52:16 [INFO] __main__: [phase=user] Raphael — Voice-first AI Desktop Assistant
12:52:16 [INFO] __main__: [phase=user] Backend: OpenRouter  |  TTS: ON
12:52:16 [INFO] memory.memory_manager: [phase=user] Memory backend: SQLite + FTS5
12:52:16 [INFO] __main__: [phase=user] [Startup] Running deferred heavy initialization...
12:52:16 [INFO] cron.scheduler: [phase=user] Cron ticker started (interval: 60s)
12:52:16 [INFO] cron.scheduler: [phase=user] Cron ticker thread started
12:52:16 [INFO] __main__: [phase=user] Cron scheduler started (interval: 60s)
12:52:16 [INFO] __main__: [phase=user] [Startup] Deferred initialization complete.
12:52:16 [INFO] modules.stt: [phase=user] STT: process_isolation=True
12:52:16 [WARNING] modules.stt: [phase=user] STT: VAD gate unavailable (no batch backend) — streaming fallback
12:52:16 [INFO] modules.stt_backends.isolated: [phase=user] STT subprocess started (PID: 32588)
12:52:16 [INFO] modules.stt: [phase=user] STT (isolated): subprocess started with backends=('moonshine',)
12:52:16 [INFO] controller.raphael_controller: [phase=user] Voice detection active (Wake word required)
12:52:16 [INFO] controller.raphael_controller: [phase=user] Speaker detection: 2 active render device(s) → speaker found
12:52:16 [ERROR] modules.stt_backends.isolated: [phase=user] STT subprocess error: No STT backends available
12:52:17 [INFO] memory.memory_manager: [phase=user] Saved (SQLite): ['daily_task_memory']
12:52:17 [INFO] orchestrator.startup: [phase=user] Daily task 'daily_news_and_deals' requires a user-created agent profile
12:52:17 [INFO] orchestrator.startup: [phase=user] Daily task 'active_tasks' requires a user-created agent profile
12:52:17 [INFO] orchestrator.startup: [phase=user] Daily task 'todo_list_items' requires a user-created agent profile
12:52:17 [INFO] orchestrator.startup: [phase=user] Daily task 'open_new_tab_edge' requires a user-created agent profile
12:52:17 [INFO] orchestrator.core: [phase=user] Recovered 40 task(s) from checkpoint
12:52:17 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
12:52:17 [INFO] orchestrator.mcp.connectors: [phase=user] Loaded 1 custom MCP_SERVERS configs
12:52:17 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP: 1 server(s) configured
12:52:17 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=startup_briefing OpenRouter/openrouter/free
12:52:18 [INFO] orchestrator.mcp.client: [phase=user] MCP server 'mws' initialized
12:52:18 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP server 'mws': 19 tools loaded
12:52:18 [INFO] orchestrator.tools: [phase=user] MCP: 19 tool(s) loaded from server(s)
12:52:18 [INFO] orchestrator.tools: [phase=user] MCP: 19 tool(s) loaded from server(s)
12:52:18 [INFO] orchestrator.log_utils: [phase=user] [PARALLEL] Phase 2: Preloaded 83 tool schemas + 83 tool implementations
12:52:18 [INFO] orchestrator.tool_audit: [phase=user] Tool audit: registry healthy (83 tools)
12:52:18 [INFO] orchestrator.agent_metrics: [phase=user] MetricsCollector subscribed to event bus
12:52:21 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:53:36 [INFO] controller.raphael_controller: [phase=user] Thinking... (Input Mode: text)
12:53:36 [INFO] orchestrator.log_utils: [req=45def333a7d7] [phase=user] System Prompt Build  (+0.00s, total 0.00s)
12:53:36 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
12:53:39 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:53:41 [INFO] httpx: [req=45def333a7d7] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:53:43 [INFO] orchestrator.log_utils: [req=45def333a7d7] [phase=user] Tool Round  1 tool(s)  (+6.75s, total 6.75s)
12:53:43 [INFO] orchestrator.core: [req=45def333a7d7] [phase=user] mcp_mws_list_servers({'include_tools': True})
12:53:48 [INFO] orchestrator.core: [req=45def333a7d7] [phase=user] tool=mcp_mws_list_servers duration=0.22s
12:53:48 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
12:53:51 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:53:51 [INFO] orchestrator.log_utils: [req=45def333a7d7] [phase=user] LLM Call  reason=tool_result OpenRouter/openrouter/free  (+7.93s, total 14.68s)
12:53:54 [INFO] httpx: [req=45def333a7d7] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:53:54 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: MINIMIZED mode (floating icon hidden)
12:53:54 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: MINIMIZED mode (floating icon hidden)
12:53:55 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
12:53:55 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
12:54:04 [INFO] orchestrator.log_utils: [req=45def333a7d7] [phase=user] Text Response  3191 chars  (+13.20s, total 27.88s)
12:54:04 [INFO] orchestrator.log_utils: [req=45def333a7d7] [phase=user] Done  (+0.01s, total 27.89s)
12:54:04 [INFO] orchestrator.log_utils: [req=45def333a7d7] [phase=user] Total: 27.89s
12:54:04 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=memory_organizer OpenRouter/openrouter/free
12:54:04 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=background_review OpenRouter/openrouter/free
12:54:06 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:54:07 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:54:12 [INFO] memory.memory_manager: [phase=user] Saved (SQLite): ['user_memory', 'daily_task_memory', 'feature_memory', 'chat_memory']
12:54:12 [INFO] orchestrator.memory_agent: [phase=user] Memory Organizer successfully saved background updates: ['user_memory', 'daily_task_memory', 'feature_memory', 'chat_memory']
12:54:19 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=memory_organizer OpenRouter/openrouter/free
12:54:23 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:54:35 [INFO] controller.raphael_controller: [phase=user] Thinking... (Input Mode: text)
12:54:35 [INFO] orchestrator.log_utils: [req=daef84a67213] [phase=user] System Prompt Build  (+0.00s, total 0.00s)
12:54:35 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
12:54:37 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
QBasicTimer::start: Timers cannot be started from another thread
QBasicTimer::start: Timers cannot be started from another thread
12:54:37 [INFO] httpx: [req=daef84a67213] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:54:38 [INFO] orchestrator.log_utils: [req=daef84a67213] [phase=user] Tool Round  1 tool(s)  (+3.15s, total 3.15s)
12:54:38 [INFO] orchestrator.core: [phase=user] tool=desktop_taskbar duration=0.09s
12:54:38 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
12:54:39 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:54:39 [INFO] orchestrator.log_utils: [req=daef84a67213] [phase=user] LLM Call  reason=tool_result OpenRouter/openrouter/free  (+1.73s, total 4.88s)
12:54:42 [INFO] httpx: [req=daef84a67213] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:55:32 [INFO] orchestrator.log_utils: [req=daef84a67213] [phase=user] Text Response  1167 chars  (+52.34s, total 57.22s)
12:55:32 [INFO] orchestrator.log_utils: [req=daef84a67213] [phase=user] Done  (+0.00s, total 57.22s)
12:55:32 [INFO] orchestrator.log_utils: [req=daef84a67213] [phase=user] Total: 57.22s
12:55:32 [INFO] memory.agent_memory: [phase=user] Auto-consolidation triggered (threshold=30 new interactions)
12:55:32 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=memory_organizer OpenRouter/openrouter/free
12:55:32 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=background_review OpenRouter/openrouter/free
12:55:35 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:55:35 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:55:39 [INFO] orchestrator.log_utils: [req=8a07c850adb2] [phase=user] Proactive Check  (+0.00s, total 0.00s)
12:55:39 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
12:55:40 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:55:40 [INFO] orchestrator.log_utils: [req=8a07c850adb2] [phase=user] LLM Call  reason=proactive_check OpenRouter/openrouter/free  (+1.07s, total 1.07s)
12:55:43 [INFO] httpx: [req=8a07c850adb2] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:55:49 [INFO] memory.memory_manager: [phase=user] Saved (SQLite): ['user_memory', 'daily_task_memory', 'feature_memory', 'chat_memory']
12:55:49 [INFO] orchestrator.memory_agent: [phase=user] Memory Organizer successfully saved background updates: ['user_memory', 'daily_task_memory', 'feature_memory', 'chat_memory']
12:56:31 [INFO] controller.raphael_controller: [phase=user] Thinking... (Input Mode: text)
12:56:31 [INFO] orchestrator.log_utils: [req=9656363677b8] [phase=user] System Prompt Build  (+0.00s, total 0.00s)
12:56:31 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
12:56:34 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:58:04 [WARNING] orchestrator.core: [req=9656363677b8] [phase=user] Memory context fetch timeout (5s)
QBasicTimer::start: Timers cannot be started from another thread
QBasicTimer::start: Timers cannot be started from another thread
12:58:05 [INFO] httpx: [req=9656363677b8] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:58:11 [INFO] orchestrator.log_utils: [req=9656363677b8] [phase=user] Tool Round  1 tool(s)  (+100.06s, total 100.06s)
12:58:12 [INFO] orchestrator.core: [phase=user] tool=desktop_snapshot_v2 duration=1.53s
12:58:12 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
12:58:15 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:58:20 [WARNING] orchestrator.core: [req=9656363677b8] [phase=user] Memory context fetch timeout (5s)
12:58:20 [INFO] orchestrator.log_utils: [req=9656363677b8] [phase=user] LLM Call  reason=tool_result OpenRouter/openrouter/free  (+9.62s, total 109.68s)
12:58:22 [INFO] httpx: [req=9656363677b8] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:58:22 [INFO] orchestrator.log_utils: [req=9656363677b8] [phase=user] Tool Round  1 tool(s)  (+1.16s, total 110.84s)
12:58:22 [INFO] orchestrator.core: [req=9656363677b8] [phase=user] ui_close_window({'title': 'Claude'})
12:58:25 [INFO] orchestrator.core: [req=9656363677b8] [phase=user] tool=ui_close_window duration=0.04s
12:58:25 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
12:58:28 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:58:30 [INFO] orchestrator.log_utils: [req=9656363677b8] [phase=user] LLM Call  reason=tool_result OpenRouter/openrouter/free  (+8.24s, total 119.08s)
12:58:32 [INFO] httpx: [req=9656363677b8] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:58:32 [INFO] orchestrator.log_utils: [req=9656363677b8] [phase=user] Tool Round  1 tool(s)  (+1.64s, total 120.72s)
12:58:32 [INFO] orchestrator.core: [req=9656363677b8] [phase=user] ui_close_window({'title': 'Notepad'})
12:58:32 [INFO] orchestrator.core: [req=9656363677b8] [phase=user] tool=ui_close_window duration=0.03s
12:58:32 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
12:58:35 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:58:39 [WARNING] orchestrator.core: [req=9656363677b8] [phase=user] Memory context fetch timeout (5s)
12:58:39 [INFO] orchestrator.log_utils: [req=9656363677b8] [phase=user] Budget Exceeded  (+7.70s, total 128.42s)
12:58:39 [INFO] orchestrator.log_utils: [req=9656363677b8] [phase=user] Done  (+0.00s, total 128.42s)
12:58:39 [INFO] orchestrator.log_utils: [req=9656363677b8] [phase=user] Total: 128.42s
12:58:39 [INFO] orchestrator.log_utils: [req=10d280a5b54f] [phase=user] Proactive Check  (+0.00s, total 0.00s)
12:58:39 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
12:58:40 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
12:58:40 [INFO] orchestrator.log_utils: [req=10d280a5b54f] [phase=user] LLM Call  reason=proactive_check OpenRouter/openrouter/free  (+0.89s, total 0.89s)
12:58:43 [INFO] httpx: [req=10d280a5b54f] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
