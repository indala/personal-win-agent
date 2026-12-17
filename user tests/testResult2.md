Initializing...

Daily tasks already executed today.

Preparing briefing...

4 pending task(s) found.

I’m sorry, but I don’t have the ability to fetch today’s news, tech deals, or control your browser settings, so I can’t create the detailed greeting you requested. If you’d like, I can still give you a friendly, productive welcome—just let me know how you’d like to proceed!

Ready.

hi

Hi! How can I help you today?

can you list tools you have end to end


⚡ Ran 2 steps [Show Details ▼]
Request budget exceeded (took >30s or >4096 tokens). Stopped execution safely.


E:\mohan\raphael>cd
E:\mohan\raphael

E:\mohan\raphael>python main.py
15:53:52 [INFO] orchestrator.plugin: [phase=user] Plugin registered: tool_logger
15:53:52 [INFO] __main__: [phase=user] Raphael — Voice-first AI Desktop Assistant
15:53:52 [INFO] __main__: [phase=user] Backend: OpenRouter  |  TTS: ON
15:53:52 [INFO] memory.memory_manager: [phase=user] Memory backend: SQLite + FTS5
15:53:52 [INFO] __main__: [phase=user] [Startup] Running deferred heavy initialization...
15:53:52 [INFO] cron.scheduler: [phase=user] Cron ticker started (interval: 60s)
15:53:52 [INFO] cron.scheduler: [phase=user] Cron ticker thread started
15:53:52 [INFO] __main__: [phase=user] Cron scheduler started (interval: 60s)
15:53:52 [INFO] __main__: [phase=user] [Startup] Deferred initialization complete.
15:53:52 [INFO] modules.stt: [phase=user] STT: process_isolation=True
15:53:52 [WARNING] modules.stt: [phase=user] STT: VAD gate unavailable (no batch backend) — streaming fallback
15:53:53 [INFO] modules.stt_backends.isolated: [phase=user] STT subprocess started (PID: 7944)
15:53:53 [INFO] modules.stt: [phase=user] STT (isolated): subprocess started with backends=('moonshine',)
15:53:53 [INFO] controller.raphael_controller: [phase=user] Voice detection active (Wake word required)
15:53:53 [INFO] controller.raphael_controller: [phase=user] Speaker detection: 2 active render device(s) → speaker found
15:53:53 [ERROR] modules.stt_backends.isolated: [phase=user] STT subprocess error: No STT backends available
15:53:54 [INFO] orchestrator.mcp.connectors: [phase=user] Loaded 1 custom MCP_SERVERS configs
15:53:54 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP: 1 server(s) configured
15:53:54 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
15:53:54 [INFO] orchestrator.core: [phase=user] Recovered 43 task(s) from checkpoint
15:53:54 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=startup_briefing OpenRouter/openrouter/free
15:53:55 [INFO] orchestrator.mcp.client: [phase=user] MCP server 'mws' initialized
15:53:55 [INFO] orchestrator.mcp.mcp_tools: [phase=user] MCP server 'mws': 19 tools loaded
15:53:55 [INFO] orchestrator.tools: [phase=user] MCP: 19 tool(s) loaded from server(s)
15:53:55 [INFO] orchestrator.tools: [phase=user] MCP: 19 tool(s) loaded from server(s)
15:53:55 [INFO] orchestrator.log_utils: [phase=user] [PARALLEL] Phase 2: Preloaded 83 tool schemas + 83 tool implementations
15:53:55 [INFO] orchestrator.tool_audit: [phase=user] Tool audit: registry healthy (83 tools)
15:53:55 [INFO] orchestrator.agent_metrics: [phase=user] MetricsCollector subscribed to event bus
15:53:56 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
15:54:11 [INFO] controller.raphael_controller: [phase=user] Thinking... (Input Mode: text)
15:54:11 [INFO] orchestrator.log_utils: [req=f8f1342e8d1e] [phase=user] System Prompt Build  (+0.00s, total 0.00s)
15:54:11 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
15:54:13 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
15:54:14 [INFO] httpx: [req=f8f1342e8d1e] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
15:54:20 [INFO] orchestrator.log_utils: [req=f8f1342e8d1e] [phase=user] Text Response  29 chars  (+8.88s, total 8.88s)
15:54:20 [INFO] orchestrator.log_utils: [req=f8f1342e8d1e] [phase=user] Done  (+0.00s, total 8.88s)
15:54:20 [INFO] orchestrator.log_utils: [req=f8f1342e8d1e] [phase=user] Total: 8.88s
15:54:48 [INFO] controller.raphael_controller: [phase=user] Thinking... (Input Mode: text)
15:54:48 [INFO] orchestrator.log_utils: [req=00733bae0d24] [phase=user] System Prompt Build  (+0.00s, total 0.00s)
15:54:48 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
15:54:51 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
15:54:52 [INFO] httpx: [req=00733bae0d24] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
15:54:54 [INFO] orchestrator.log_utils: [req=00733bae0d24] [phase=user] Tool Round  1 tool(s)  (+5.69s, total 5.69s)
15:54:54 [INFO] orchestrator.core: [req=00733bae0d24] [phase=user] mcp_mws_list_servers({'include_tools': True})
15:54:57 [INFO] orchestrator.core: [req=00733bae0d24] [phase=user] tool=mcp_mws_list_servers duration=0.11s
15:54:57 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
15:55:01 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
15:55:01 [INFO] orchestrator.log_utils: [req=00733bae0d24] [phase=user] LLM Call  reason=tool_result OpenRouter/openrouter/free  (+7.09s, total 12.78s)
15:55:04 [INFO] httpx: [req=00733bae0d24] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
15:55:12 [INFO] orchestrator.log_utils: [req=00733bae0d24] [phase=user] Tool Round  1 tool(s)  (+11.36s, total 24.14s)
15:55:12 [INFO] orchestrator.core: [req=00733bae0d24] [phase=user] mcp_mws_list_servers({'include_tools': False})
15:55:12 [INFO] orchestrator.core: [req=00733bae0d24] [phase=user] tool=mcp_mws_list_servers duration=0.01s
15:55:12 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
15:55:16 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
15:55:59 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
15:56:00 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
15:56:03 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
15:56:10 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
15:56:12 [WARNING] orchestrator.core: [req=00733bae0d24] [phase=user] Memory context fetch timeout (5s)
15:56:12 [INFO] orchestrator.log_utils: [req=00733bae0d24] [phase=user] Budget Exceeded  (+59.65s, total 83.79s)
15:56:12 [INFO] orchestrator.log_utils: [req=00733bae0d24] [phase=user] Done  (+0.00s, total 83.79s)
15:56:12 [INFO] orchestrator.log_utils: [req=00733bae0d24] [phase=user] Total: 83.79s
15:56:12 [INFO] orchestrator.log_utils: [req=aea2f33ec8c1] [phase=user] Proactive Check  (+0.00s, total 0.00s)
15:56:12 [INFO] orchestrator.log_utils: [phase=user] LLM Call  reason=get_context OpenRouter/openrouter/free
15:56:12 [INFO] controller.raphael_controller: [phase=user] Raphael UI state updated: WINDOW mode
15:56:15 [INFO] httpx: [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
15:56:15 [INFO] orchestrator.log_utils: [req=aea2f33ec8c1] [phase=user] LLM Call  reason=proactive_check OpenRouter/openrouter/free  (+2.76s, total 2.76s)
15:56:18 [INFO] httpx: [req=aea2f33ec8c1] [phase=user] HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "HTTP/2 200 OK"
