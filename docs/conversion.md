I would recommend a **database-backed Agent Registry + Agent Factory architecture** for PAI.

The important design decision is this: **don't treat the desktop assistant, agent definitions, running agents, and human users as the same kind of profile.** They have different responsibilities and should be modelled separately.

You already have two important pieces in Raphael:

- The main desktop agent, which uses the central orchestration loop and shared system instructions.
- Dynamic subagents, currently described as being stored in `mcp_agent_profiles.json` and instantiated through `DynamicProfileAgent`.

We should evolve these into one coherent architecture without unnecessarily rewriting the working agent runtime.

## **1. First, define the concepts**

I would use four distinct concepts.

**1. Agent Identity**

The name and basic identity of the desktop assistant.

Example: Raphael, Jarvis, Nova.

Same main system instructions

**2. Agent Definition**

A saved specification describing an agent that can be instantiated.

Example: Researcher, Coder, File Manager.

**3. Agent Instance**

A running agent created from an Agent Definition for a particular task.

Example: Researcher instance investigating a particular repository.

**4. User Profile**

The human using PAI, potentially identified through speaker recognition.

Example: Mohan's preferences, permissions, and personal memory.

Why separate them?

An agent's name is not its configuration. Its configuration is not its running state. And neither is the human user's identity.

This distinction prevents future architectural problems when you introduce multiple agents, multiple users, or concurrent tasks.

## **2. Main desktop agent: keep it simple**

Your requirement is important:

> The main desktop agent should use the same system instructions. Only its name should be dynamic.

I agree.

Do not create a separate system prompt for every desktop identity. Do not create a new agent definition every time someone changes the assistant's name.

Instead, have one global desktop-agent prompt template:

```
You are {agent_name}, the user's personal AI assistant.

[Existing PAI desktop-agent instructions]

Your responsibilities:
[Existing responsibilities]
```

The prompt builder resolves `{agent_name}` from the active desktop identity.

The desktop identity record only needs a few fields:

- `id`
- `display_name`
- `wake_word`
- `created_at`
- `updated_at`

The default identity can be created during the first-run migration or onboarding.

Changing the name should update the database record, not the system prompt architecture.

## **3. Database design**

Since PAI already uses SQLite for memory, I would prefer a database-backed design rather than introducing more JSON files for persistent agent configuration.

I would use these tables:

`desktop_identity`

Stores the main assistant's identity.

One active desktop identity initially.

```
id
display_name
wake_word
created_at
updated_at
```

`agent_definitions`

Stores reusable agent definitions.

```
id
name
description
role
instructions
tips
allowed_tools
model_config
is_enabled
created_at
updated_at
```

`agent_runs`

Stores execution records for instantiated agents.

```
id
definition_id
task_id
status
input_summary
result_summary
started_at
completed_at
```

`user_profiles`

Stores human user identities.

```
id
display_name
speaker_id
preferences
created_at
updated_at
```

`agent_memory`

Stores agent-specific memory, if your existing memory architecture supports this ownership model.

```
id
owner_type
owner_id
memory_type
content
metadata
created_at
```

A few important implementation details:

- Use UUIDs or stable IDs, not display names as database identifiers.
- Store structured fields such as tool allowlists and model configuration as validated JSON.
- Add foreign keys and indexes.
- Enable SQLite foreign-key enforcement.
- Use migrations rather than creating tables automatically throughout application startup.
- Keep credentials and API secrets in your existing secure configuration/credential storage, not in agent definitions.

### **One database or multiple databases?**

My preference is one canonical PAI SQLite database for operational state and memory, provided your current memory store can support schema migrations cleanly.

If the existing memory database has tightly coupled storage assumptions, retain it as a separate memory database temporarily. Don't force a risky migration merely to achieve one-file storage.

The important thing is that the application has one clear persistence layer and one migration strategy.

## **4. How dynamic agent creation should work**

This is the most interesting part of your question.

An agent should not need a Python class or a new source file every time someone creates one.

Instead, PAI should use an **Agent Factory**.

## **Dynamic agent lifecycle**

**User / Main Desktop Agent**

Requests a new agent for a task.

**Agent Definition Service**

Validates the name, role, instructions, tools and model configuration.

**Agent Registry**

Saves the definition in SQLite.

**Agent Factory**

Loads the definition and constructs a runtime agent.

**Agent Instance**

Executes the task using the shared orchestration infrastructure.

**Run Manager**

Records results, handles lifecycle and releases resources.

For example, imagine the main desktop agent receives this request:

"Create an agent that specializes in researching Python repositories."

PAI could create this definition:

```
{    "name": "Python Researcher",    "role": "Software Research Agent",    "instructions": "Analyze Python repositories...",    "allowed_tools": [        "git_status",        "git_log",        "explorer_search"    ]}
```

The definition is validated and saved.

Then:

```
agent = agent_factory.create(    definition_id="python-researcher")result = await agent.run(    task="Analyze the repository architecture")
```

The factory constructs an instance using your existing `BaseAgent`, tool execution, context management and LLM infrastructure.

**The key distinction:** creating an agent definition does not necessarily start an agent. Instantiation happens when a task requires it.

This also allows you to create an agent once and run multiple independent instances from the same definition.

## **5. Don't duplicate the agent runtime**

This is where I would be particularly careful with your existing architecture.

You already have:

- `BaseAgent`
- `DynamicProfileAgent`
- `ToolExecutor`
- `SystemPromptBuilder`
- Context management
- Model/provider abstraction
- MCP integration
- Memory management

I would not introduce another orchestration engine just for dynamic agents.

Instead:

| Component       | Responsibility                      |
| --------------- | ----------------------------------- |
| AgentRegistry   | CRUD and persistence of definitions |
| AgentFactory    | Create runtime instances            |
| AgentRuntime    | Common execution contract           |
| AgentContext    | Task-specific context               |
| ToolPolicy      | Validate available tools            |
| AgentRunManager | Manage execution lifecycle          |
| MemoryService   | Resolve memory ownership and access |

`DynamicProfileAgent` could eventually become a runtime implementation constructed by the factory, rather than being responsible for both profile storage and agent creation.

## **6. Memory isolation: an important architectural decision**

I would avoid automatically giving every agent access to the entire desktop assistant's memory.

Consider three memory scopes:

| Scope                | Example                               | Access                                     |
| -------------------- | ------------------------------------- | ------------------------------------------ |
| User memory          | User preferences                      | Authorized agents                          |
| Desktop-agent memory | Main assistant's accumulated context  | Main assistant                             |
| Agent memory         | Researcher's learned task information | That agent or explicitly authorized agents |

For example:

- Your desktop assistant remembers your preferred coding style.
- A Researcher agent remembers the findings of its repository investigation.
- A Coding agent can receive relevant user preferences and authorized Researcher findings.
- The Researcher should not automatically see unrelated private desktop conversations.

This should be enforced through memory-access policies, not merely through prompt instructions.

Also, don't confuse a saved agent definition with a memory namespace. A definition can be reused across multiple instances, but each instance may need isolated task context.

## **7. What happens to the existing JSON-based agents?**

Based on the architecture you described, `mcp_agent_profiles.json` currently holds dynamic agent definitions.

I would migrate it rather than maintain two competing sources of truth.

Suggested migration:

1. Create the SQLite agent-definition tables.
2. Read existing JSON definitions.
3. Validate and normalize each definition.
4. Import them while preserving their IDs and tool permissions.
5. Verify counts and content against the original file.
6. Mark the migration as complete.
7. Retain the original JSON as a backup until verification succeeds.
8. Make SQLite the only writable source of truth.

Do not silently discard definitions that fail validation. Report them for manual recovery.

## **8. My proposed PAI architecture**

This is how I would organize the major responsibilities:

```
PAI
│
├── Application
│   ├── Desktop
│   ├── CLI
│   └── MCP Server
│
├── Identity
│   ├── DesktopIdentity
│   └── UserProfiles
│
├── Agents
│   ├── AgentRegistry
│   ├── AgentFactory
│   ├── AgentRuntime
│   ├── AgentRunManager
│   └── AgentLifecycle
│
├── Orchestration
│   ├── MainOrchestrator
│   ├── ContextEngine
│   ├── PromptBuilder
│   └── ToolExecutor
│
├── Memory
│   ├── MemoryService
│   ├── MemoryRepository
│   └── MemoryPolicy
│
├── Providers
│   ├── LLM
│   ├── STT
│   └── TTS
│
├── Integrations
│   ├── MCP
│   └── MWS
│
└── Persistence
    ├── SQLite
    ├── Repositories
    └── Migrations
```

This is a logical separation, not a recommendation to create all these folders immediately.

## **9. Implementation order I recommend**

Don't implement everything simultaneously.

1. **Phase 1 — Identity decoupling**

   Remove hardcoded Raphael identity from the desktop agent. Add dynamic name and wake-word resolution.
2. **Phase 2 — Agent Registry**

   Migrate `mcp_agent_profiles.json` into SQLite and establish a single source of truth.
3. **Phase 3 — Agent Factory**

   Separate definition storage from runtime construction. Reuse `BaseAgent` and the existing execution infrastructure.
4. **Phase 4 — Agent lifecycle**

   Add instance management, task association, cancellation, cleanup and execution records.
5. **Phase 5 — Memory ownership**

   Introduce explicit memory scopes and access policies.
6. **Phase 6 — User profiles**

   Add multi-user and speaker recognition integration when the rest of the identity model is stable.

## **10. Three decisions I'd make now**

1. **Don't call everything a Profile.** Use `DesktopIdentity`, `AgentDefinition`, `AgentInstance`, and `UserProfile`.
2. **Don't dynamically generate Python classes.** Generate validated agent definitions and instantiate them through a controlled factory.
3. **Don't give agents unrestricted access to tools or memory.** Resolve permissions explicitly when constructing each instance.

My overall recommendation is to make PAI a reusable agent runtime, not just a desktop assistant with customizable names.

One further architectural opportunity: eventually, the main desktop assistant itself could use the same `AgentRuntime` contract as dynamically created agents, while retaining its special desktop orchestration responsibilities. That would reduce duplicated execution logic without forcing the main assistant to behave like an ordinary subagent.

**Before implementation, I'd want to inspect the current&#x20;**`BaseAgent`**,&#x20;**`DynamicProfileAgent`**,&#x20;**`mcp_agent_profiles.py`**,&#x20;**`sqlite_store.py`**, and prompt builder together.** That will tell us which abstractions already exist and where to introduce the registry and factory without duplicating existing functionality.