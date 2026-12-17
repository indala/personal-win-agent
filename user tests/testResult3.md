Initializing...

Preparing briefing...

Resuming from last session...

Good evening — welcome back. I’m still here, ready whenever you are. What shall we do tonight?

Ready.

hi

Hi! 👋 I'm Raphael, your AI desktop assistant. How can I help you today?
I can assist with things like:
•  Windows/desktop tasks — launching apps, managing windows, volume control, power options
•  Files & documents — Word, Excel, PDFs, code
•  Web research — searching, crawling pages
•  Databases, Git, terminals — and much more
What would you like to do?

Waking up... (Always listening)

can you list all tools you have , also my name was mohan

Microphone off.


⚡ Ran 2 steps [Show Details ▼]
Request budget exceeded (took >30s or >4096 tokens). Stopped execution safely.
Microsoft Windows [Version 10.0.26300.10075]
(c) Microsoft Corporation. All rights reserved.

C:\Users\Mohan Kumar Indala>z:

Z:\>cd projects

Z:\projects>cd raphael

Z:\projects\raphael>python main.py --dev
22:15:49 [INFO] orchestrator.plugin: [phase=user] Plugin registered: tool_logger
22:15:49 [INFO] __main__: [phase=user] Raphael — Voice-first AI Desktop Assistant
22:15:49 [INFO] __main__: [phase=user] Backend: OpenRouter  |  TTS: ON
22:15:49 [INFO] memory.memory_manager: [phase=user] Memory backend: SQLite + FTS5
22:15:49 [INFO] __main__: [phase=user] [Startup] Running deferred heavy initialization...
22:15:49 [INFO] orchestrator.dep_check: [phase=user]   ✓ Playwright (Browser automation) — available
22:15:49 [INFO] orchestrator.dep_check: [phase=user]   ✓ Pillow (Image processing) — available
22:15:50 [INFO] cron.scheduler: [phase=user] Cron ticker started (interval: 60s)
22:15:50 [INFO] cron.scheduler: [phase=user] Cron ticker thread started
22:15:50 [INFO] __main__: [phase=user] Cron scheduler started (interval: 60s)
22:15:50 [INFO] __main__: [phase=user] [Startup] Deferred initialization complete.
22:15:50 [INFO] orchestrator.dep_check: [phase=user]   ✓ Plotly (Interactive charts) — available
22:15:51 [INFO] orchestrator.dep_check: [phase=user]   ✓ python-docx (Word documents) — available
22:15:51 [INFO] modules.stt: [phase=user] STT: process_isolation=True
22:15:53 [INFO] orchestrator.dep_check: [phase=user]   ✓ openpyxl (Excel files) — available
22:15:54 [INFO] orchestrator.dep_check: [phase=user]   ✓ python-pptx (PowerPoint files) — available
22:15:55 [INFO] orchestrator.dep_check: [phase=user]   ✓ pypdf (PDF processing) — available
22:15:55 [INFO] orchestrator.dep_check: [phase=user]   ✓ ddgs (DuckDuckGo web search) — available
22:15:56 [INFO] orchestrator.dep_check: [phase=user]   ✓ edge-tts (Edge TTS engine) — available
22:15:57 [INFO] orchestrator.core: [phase=user] Recovered 50 task(s) from checkpoint
22:15:59 [WARNING] orchestrator.mcp.connectors: [phase=user] Ignoring mws override because its executable is unavailable: C:/Users/admin/AppData/Local/Python/pythoncore-3.14-64/python.exe
22:15:59 [INFO] orchestrator.mcp.connectors: [phase=user] Loaded 1 custom MCP_SERVERS configs
22:15:59 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP: 1 server(s) configured
22:16:04 [INFO] orchestrator.mcp.client: [phase=user] MCP server 'mws' initialized
22:16:04 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP server 'mws': 19 tools loaded
22:16:04 [INFO] orchestrator.tools: [phase=user] MCP: 19 tool(s) loaded from server(s)
22:16:04 [INFO] orchestrator.tool_audit: [phase=user] Tool audit: registry healthy (83 tools)
22:16:04 [INFO] orchestrator.agent_metrics: [phase=user] MetricsCollector subscribed to event bus
22:16:15 [INFO] modules.stt_backends.moonshine: [phase=user] Loading local Moonshine model 'moonshine/base'...
22:16:15 [INFO] modules.stt: [phase=user] STT: using VAD-gated pipeline (batch=['moonshine'])
22:16:15 [INFO] modules.stt_backends.moonshine: [phase=user] Local Moonshine model 'moonshine/base' ready
22:16:15 [INFO] modules.voice_pipeline: [phase=user] VAD gate PortAudio host API: MME
22:16:17 [INFO] modules.voice_pipeline: [phase=user] VAD gate active (engine=silero, wake_required=True, batch=['moonshine'])
22:16:17 [INFO] controller.raphael_controller: [phase=user] Voice detection active (VAD-gated pipeline)
22:16:17 [INFO] controller.raphael_controller: [phase=user] Speaker detection: 1 active render device(s) → speaker found
22:16:18 [INFO] orchestrator.log_utils: [phase=user] [PARALLEL] Phase 2: Preloaded 83 tool schemas + 83 tool implementations
22:16:19 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
22:16:19 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=startup_briefing OpenRouter/openrouter/free
22:16:28 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
22:16:39 [ERROR] modules.tts_backends.edgetts_backend: [phase=user] EdgeTTS failed: 403, message='Invalid response status', url='wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1?TrustedClientToken=6A5AA1D4EAFF4E9FB37E23D68491D6F4&ConnectionId=d4a50f8b4f8049229ac830657a45f640&Sec-MS-GEC=EAAEC382E10009F6A2CB18DEDD62059297C4B4377BE6CEFE222E36F8D69F26D5&Sec-MS-GEC-Version=1-143.0.3650.75'
22:16:39 [WARNING] modules.tts: [phase=user] TTS backend 'edgetts' failed: 403, message='Invalid response status', url='wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1?TrustedClientToken=6A5AA1D4EAFF4E9FB37E23D68491D6F4&ConnectionId=d4a50f8b4f8049229ac830657a45f640&Sec-MS-GEC=EAAEC382E10009F6A2CB18DEDD62059297C4B4377BE6CEFE222E36F8D69F26D5&Sec-MS-GEC-Version=1-143.0.3650.75' — trying fallback
22:16:47 [INFO] controller.raphael_controller: [phase=user] Thinking... (Input Mode: text)
22:16:47 [INFO] orchestrator.log_utils: [req=8d6d51d772e8] [phase=user] System Prompt Build  (+0.00s, total 0.00s)
22:16:48 [INFO] httpx: [req=8d6d51d772e8] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
22:16:50 [INFO] orchestrator.log_utils: [req=8d6d51d772e8] [phase=user] Text Response  370 chars  (+3.42s, total 3.42s)
22:16:50 [INFO] orchestrator.log_utils: [req=8d6d51d772e8] [phase=user] Done  (+0.02s, total 3.44s)
22:16:50 [INFO] orchestrator.log_utils: [req=8d6d51d772e8] [phase=user] Total: 3.44s
22:16:50 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=background_review OpenRouter/openrouter/free
22:16:51 [ERROR] modules.tts_backends.edgetts_backend: [phase=user] EdgeTTS failed: 403, message='Invalid response status', url='wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1?TrustedClientToken=6A5AA1D4EAFF4E9FB37E23D68491D6F4&ConnectionId=107e11d42cb14102a3436d7f68442ab1&Sec-MS-GEC=EAAEC382E10009F6A2CB18DEDD62059297C4B4377BE6CEFE222E36F8D69F26D5&Sec-MS-GEC-Version=1-143.0.3650.75'
22:16:51 [WARNING] modules.tts: [phase=user] TTS backend 'edgetts' failed: 403, message='Invalid response status', url='wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1?TrustedClientToken=6A5AA1D4EAFF4E9FB37E23D68491D6F4&ConnectionId=107e11d42cb14102a3436d7f68442ab1&Sec-MS-GEC=EAAEC382E10009F6A2CB18DEDD62059297C4B4377BE6CEFE222E36F8D69F26D5&Sec-MS-GEC-Version=1-143.0.3650.75' — trying fallback
22:17:01 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
22:24:41 [INFO] orchestrator.log_utils: [req=d05a08084398] [phase=user] Proactive Check  (+0.00s, total 0.00s)
22:24:41 [INFO] controller.raphael_controller: [phase=user] Going to sleep... (Wake word required)
22:24:41 [INFO] orchestrator.log_utils: [req=d05a08084398] [phase=user] LLM Call  reason=proactive_check OpenRouter/openrouter/free  (+0.10s, total 0.10s)
22:24:53 [INFO] httpx: [req=d05a08084398] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
22:25:03 [INFO] controller.raphael_controller: [phase=user] Reloading configuration and connections...
22:25:04 [WARNING] orchestrator.mcp.connectors: [phase=user] Ignoring mws override because its executable is unavailable: C:/Users/admin/AppData/Local/Python/pythoncore-3.14-64/python.exe
22:25:04 [INFO] orchestrator.mcp.connectors: [phase=user] Loaded 1 custom MCP_SERVERS configs
22:25:04 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP: 1 server(s) configured
22:25:06 [INFO] orchestrator.mcp.client: [phase=user] MCP server 'mws' initialized
22:25:06 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP server 'mws': 19 tools loaded
22:25:06 [INFO] orchestrator.tools: [phase=user] MCP: 19 tool(s) loaded from server(s)
22:25:06 [INFO] controller.raphael_controller: [phase=user] Reload complete. All servers and configurations restarted successfully.
22:25:06 [INFO] controller.raphael_controller: [phase=user] Reloading configuration and connections...
22:25:06 [WARNING] orchestrator.mcp.connectors: [phase=user] Ignoring mws override because its executable is unavailable: C:/Users/admin/AppData/Local/Python/pythoncore-3.14-64/python.exe
22:25:06 [INFO] orchestrator.mcp.connectors: [phase=user] Loaded 1 custom MCP_SERVERS configs
22:25:06 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP: 1 server(s) configured
22:25:08 [INFO] orchestrator.mcp.client: [phase=user] MCP server 'mws' initialized
22:25:08 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP server 'mws': 19 tools loaded
22:25:08 [INFO] orchestrator.tools: [phase=user] MCP: 19 tool(s) loaded from server(s)
22:25:08 [INFO] controller.raphael_controller: [phase=user] Reload complete. All servers and configurations restarted successfully.
22:25:08 [INFO] controller.raphael_controller: [phase=user] Reloading configuration and connections...
22:25:08 [WARNING] orchestrator.mcp.connectors: [phase=user] Ignoring mws override because its executable is unavailable: C:/Users/admin/AppData/Local/Python/pythoncore-3.14-64/python.exe
22:25:08 [INFO] orchestrator.mcp.connectors: [phase=user] Loaded 1 custom MCP_SERVERS configs
22:25:08 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP: 1 server(s) configured
22:25:11 [INFO] orchestrator.mcp.client: [phase=user] MCP server 'mws' initialized
22:25:11 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP server 'mws': 19 tools loaded
22:25:11 [INFO] orchestrator.tools: [phase=user] MCP: 19 tool(s) loaded from server(s)
22:25:11 [INFO] controller.raphael_controller: [phase=user] Reload complete. All servers and configurations restarted successfully.
22:25:11 [INFO] controller.raphael_controller: [phase=user] Reloading configuration and connections...
22:25:11 [WARNING] orchestrator.mcp.connectors: [phase=user] Ignoring mws override because its executable is unavailable: C:/Users/admin/AppData/Local/Python/pythoncore-3.14-64/python.exe
22:25:11 [INFO] orchestrator.mcp.connectors: [phase=user] Loaded 1 custom MCP_SERVERS configs
22:25:11 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP: 1 server(s) configured
22:25:13 [INFO] orchestrator.mcp.client: [phase=user] MCP server 'mws' initialized
22:25:13 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP server 'mws': 19 tools loaded
22:25:13 [INFO] orchestrator.tools: [phase=user] MCP: 19 tool(s) loaded from server(s)
22:25:13 [INFO] controller.raphael_controller: [phase=user] Reload complete. All servers and configurations restarted successfully.
22:25:19 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
22:25:22 [ERROR] modules.tts_backends.edgetts_backend: [phase=user] EdgeTTS failed: 403, message='Invalid response status', url='wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1?TrustedClientToken=6A5AA1D4EAFF4E9FB37E23D68491D6F4&ConnectionId=d8282479e05746d991f96cdb1cd28182&Sec-MS-GEC=98A104461B2884D6EFACE5DA4EACCB77E00A07846295D978F207260D0CEB568B&Sec-MS-GEC-Version=1-143.0.3650.75'
22:25:22 [WARNING] modules.tts: [phase=user] TTS backend 'edgetts' failed: 403, message='Invalid response status', url='wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1?TrustedClientToken=6A5AA1D4EAFF4E9FB37E23D68491D6F4&ConnectionId=d8282479e05746d991f96cdb1cd28182&Sec-MS-GEC=98A104461B2884D6EFACE5DA4EACCB77E00A07846295D978F207260D0CEB568B&Sec-MS-GEC-Version=1-143.0.3650.75' — trying fallback
22:25:48 [INFO] controller.raphael_controller: [phase=user] Thinking... (Input Mode: text)
22:25:48 [INFO] orchestrator.log_utils: [req=1069117f2ce1] [phase=user] System Prompt Build  (+0.00s, total 0.00s)
22:25:59 [INFO] httpx: [req=1069117f2ce1] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
22:26:06 [INFO] orchestrator.log_utils: [req=1069117f2ce1] [phase=user] Tool Round  1 tool(s)  (+17.40s, total 17.40s)
22:26:06 [INFO] orchestrator.core: [req=1069117f2ce1] [phase=user] mcp_mws_list_servers({'include_tools': True, 'include_signatures': False, 'refresh': False})
22:26:08 [INFO] modules.stt_backends.registry: [phase=user] Transcribing with STT backend: moonshine
22:26:09 [INFO] orchestrator.core: [req=1069117f2ce1] [phase=user] tool=mcp_mws_list_servers duration=0.57s
22:26:09 [INFO] orchestrator.log_utils: [req=1069117f2ce1] [phase=user] LLM Call  reason=tool_result OpenRouter/openrouter/free  (+3.36s, total 20.75s)
22:26:12 [INFO] modules.stt_backends.registry: [phase=user] STT success via 'moonshine' (0 chars, 4146ms) -> ""
22:26:12 [INFO] httpx: [req=1069117f2ce1] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
22:26:38 [ERROR] modules.tts_backends.edgetts_backend: [phase=user] EdgeTTS failed: 403, message='Invalid response status', url='wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1?TrustedClientToken=6A5AA1D4EAFF4E9FB37E23D68491D6F4&ConnectionId=ee74fb83a16f4013ae5dd271025054ba&Sec-MS-GEC=98A104461B2884D6EFACE5DA4EACCB77E00A07846295D978F207260D0CEB568B&Sec-MS-GEC-Version=1-143.0.3650.75'
22:26:38 [WARNING] modules.tts: [phase=user] TTS backend 'edgetts' failed: 403, message='Invalid response status', url='wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1?TrustedClientToken=6A5AA1D4EAFF4E9FB37E23D68491D6F4&ConnectionId=ee74fb83a16f4013ae5dd271025054ba&Sec-MS-GEC=98A104461B2884D6EFACE5DA4EACCB77E00A07846295D978F207260D0CEB568B&Sec-MS-GEC-Version=1-143.0.3650.75' — trying fallback
22:26:52 [INFO] orchestrator.log_utils: [req=1069117f2ce1] [phase=user] Tool Round  1 tool(s)  (+43.34s, total 64.09s)
22:26:52 [INFO] orchestrator.core: [req=1069117f2ce1] [phase=user] mcp_mws_list_servers({'include_tools': True, 'include_signatures': False, 'refresh': True})
22:27:25 [INFO] orchestrator.core: [req=1069117f2ce1] [phase=user] tool=mcp_mws_list_servers duration=32.42s
22:27:25 [INFO] orchestrator.log_utils: [req=1069117f2ce1] [phase=user] Budget Exceeded  (+32.45s, total 96.54s)
22:27:25 [INFO] orchestrator.log_utils: [req=1069117f2ce1] [phase=user] Done  (+0.00s, total 96.54s)
22:27:25 [INFO] orchestrator.log_utils: [req=1069117f2ce1] [phase=user] Total: 96.54s
