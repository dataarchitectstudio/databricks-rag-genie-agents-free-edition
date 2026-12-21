# Data Architect Studio — Custom AI Agent on Databricks

Build, run and deploy a custom AI agent on Databricks with the **Agent Bricks CLI**. The agent answers
company-policy questions from PDF documents (Unity Catalog function + Vector Search) and answers sales
questions in plain English (Genie agent), with a dark, branded chat UI.

![Architecture of the Data Architect Studio custom agent](docs/architecture.svg)

---

## What you get

| Capability | How it works |
|---|---|
| **Policy Q&A (RAG)** | A Unity Catalog SQL function (`search_doc_chunks`) searches a Vector Search index of policy PDFs. The agent answers only from the returned chunks and cites the file. |
| **Sales Q&A (text-to-SQL)** | A Genie agent over `samples.bakehouse` turns a question into SQL, runs it on a SQL warehouse and returns the figures. |
| **Human approval** | The `send_message` tool pauses until a person approves or rejects it. |
| **Memory** | Chat history (Session store) and long-term facts (Memory store), created by the deploy command. |
| **Tracing** | Every run, tool call and token count is recorded in MLflow. |
| **Chat UI** | Dark navy and gold theme, logo, social icons, streaming answers, email never shown on screen. |

---

## What the UI looks like

**Welcome screen** — branded header with the logo and social icons, example questions to click, and the
Capabilities panel (sessions, tools, memory, traces) on the left.

![Welcome screen of the Data Architect Studio chat UI](docs/ui-welcome.png)

**Conversation** — the agent lists its tools, then answers a policy question through the Unity Catalog search
function. The Events panel on the right shows the live runtime payloads, with email addresses masked.

![Chat conversation with tool results and the Events panel](docs/ui-chat.png)

---

## Prerequisites

| Need | Check |
|---|---|
| A Databricks workspace with **Databricks Apps**, **Genie** and **Vector Search** enabled | Free Edition works for this project |
| **Databricks CLI**, the current Go-based one (not the old `databricks-cli` pip package) | `databricks --version` |
| **Python 3.10 or newer** (3.12 recommended) | `python3 --version` |
| **uv** (fast Python installer) | `uv --version` · install: `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| **Git** | `git --version` |
| The RAG assets from this repo already created: the table `workspace.rag_demo.doc_chunks`, the Vector Search index `workspace.rag_demo.doc_chunks_idx` and the function `workspace.rag_demo.search_doc_chunks` | See `../notebooks/` and `../sql/01_create_search_function.sql` |
| A Genie agent over `samples.bakehouse` | See `../genie-agents/02-bakehouse-agent.md` |

> **Security:** sign in with OAuth only. Never paste a password, token or API key into a chat, a file in the repo
> or a command. The steps below never need one.

---

## Step-by-step: clone, configure, run and deploy

### Step 1 — Clone the repository

```bash
git clone https://github.com/dataarchitectstudio/databricks-rag-genie-agents-free-edition.git
cd databricks-rag-genie-agents-free-edition/agentbricks-custom-agent
```

The agent project is in `my-agent/`. The RAG notebooks, SQL and Genie agent guides it relies on are in the sibling
folders `../notebooks`, `../sql` and `../genie-agents`.

### Step 2 — Install the Agent Bricks CLI in a virtual environment

The package needs Python 3.10 or newer. `uv` can create the right Python for you:

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install databricks-agentbricks
agentbricks --version
```

If your system Python is already 3.10 or newer you can use `pip install databricks-agentbricks` instead.

### Step 3 — Sign in to Databricks with OAuth

Create a browser-based sign-in profile, then make it the default for `agentbricks`:

```bash
databricks auth login --host https://<your-workspace>.cloud.databricks.com --profile <profile>
databricks auth profiles                 # the profile should show Valid = YES
agentbricks login --profile <profile>    # saves it as the default
```

A browser window opens for the sign-in. Nothing secret is typed into the terminal.

### Step 4 — Point the project at your own workspace objects

The cloned code references objects from the original workspace. Replace them with yours in
[`my-agent/agent.toml`](my-agent/agent.toml).

1. **Find your Genie agent id**

   ```bash
   databricks genie list-spaces --profile <profile>
   ```

   Copy the `space_id` of the Bakehouse agent (32 characters).

2. **Edit the two tool bindings** (or re-add them with the CLI):

   ```bash
   cd my-agent
   agentbricks tools add uc-function workspace.rag_demo.search_doc_chunks --name search_policy_documents
   agentbricks tools add genie-agent <YOUR_GENIE_SPACE_ID> --name bakehouse_sales_data
   ```

   If a binding with the same name already exists, change the value in `agent.toml` instead.

3. **Check the model is available in your workspace** and pick one that handles tool calls well:

   ```bash
   agentbricks experimental models list
   ```

   The default is set in `my-agent/agent/agent.py` (`MODEL = ... "system.ai.gpt-oss-120b"`).

4. **Set your local profile** so `agentbricks dev` knows who you are:

   ```bash
   cp .env.example .env
   # then set DATABRICKS_CONFIG_PROFILE=<profile> inside .env  (the .env file is git-ignored)
   ```

### Step 4b — Test the policy function once (optional but quick)

```bash
databricks experimental aitools tools query \
  "SELECT source_path, left(chunk_text,80) FROM workspace.rag_demo.search_doc_chunks('refund window')" \
  --profile <profile>
```

You should see rows from `refund_policy.pdf`. If this fails, fix the Vector Search index first.

### Step 5 — Run the agent locally

From `my-agent/`:

```bash
agentbricks dev
```

Open **http://localhost:8000**. The first start downloads dependencies and can take a minute or two.

Try these in the chat:

| Question | Should use |
|---|---|
| "How many days do customers have to return an item for a refund?" | `search_policy_documents` and cite `refund_policy.pdf` |
| "Which 3 franchises have the highest total revenue?" | `bakehouse_sales_data` (Genie) with a table and the SQL |
| "Send a message to the team saying the report is ready." | `send_message`, paused for your approval |

You can also call the API directly:

```bash
curl -s -X POST localhost:8000/api/invocations -H 'content-type: application/json' \
  -d "{\"id\":\"$(uuidgen)\",\"session_id\":\"test-1\",\"input\":{\"messages\":[{\"role\":\"user\",\"content\":\"Say hello\"}]}}"
```

Stop the server with `Ctrl+C`.

### Step 6 — Run the tests

```bash
uv run pytest -q
```

Expected: `43 passed, 1 skipped`.

### Step 7 — Deploy to Databricks Apps

```bash
agentbricks deploy my-agent
```

What this one command does:

- Uploads the project to your workspace and creates the app `agent-bricks-my-agent`.
- Creates the **Session store** and **Memory store** named in `agent.toml`.
- Binds the MLflow tracing experiment.
- Waits until the agent answers, then prints the app URL.

A first deploy takes about 3 to 5 minutes. Redeploys take about a minute.

If it stops with *"missing required user API scopes"*, run it once with the flag the message names. It only adds the
scopes your Genie and Unity Catalog tools need to this app:

```bash
agentbricks deploy my-agent --allow-user-scope-update
```

### Step 8 — Test the deployed agent

```bash
agentbricks deployments get agent-bricks-my-agent       # status and URL
agentbricks endpoint invoke agent-bricks-my-agent --path /api/invocations \
  --json "{\"id\":\"$(uuidgen)\",\"session_id\":\"$(uuidgen)\",\"input\":[{\"role\":\"user\",\"content\":\"What is the refund window?\"}]}"
agentbricks deployments logs agent-bricks-my-agent      # tail the logs
```

Open the app URL in a browser where you are signed in to the same workspace to use the chat page.
Without a sign-in the URL redirects to the Databricks login and API calls return 401.

---

## Project layout

```
agentbricks-custom-agent/
├── README.md                  ← this guide
├── docs/                      ← architecture.svg (animated) and the two UI screenshots
└── my-agent/
    ├── agent.toml             ← tool bindings, memory/session stores, tracing experiment
    ├── app.yaml               ← how Databricks Apps starts the server
    ├── agent/
    │   ├── agent.py           ← LangGraph agent, system prompt, model, approval list
    │   ├── mcps.py            ← optional extra MCP servers
    │   └── tools/             ← local Python tools (send_message, get_current_time)
    ├── runtime/               ← FastAPI server, request adapter, chat UI routes
    ├── ui/                    ← chat page: index.htm, styles.css, brand.css, app.js, logo
    └── tests/                 ← pytest suite
```

## Customising

| I want to… | Change |
|---|---|
| Change what the agent says or which tool it picks | `SYSTEM_PROMPT` in `my-agent/agent/agent.py` |
| Use another model | `MODEL` in `agent.py`, or `agentbricks experimental models set` |
| Add another tool | `agentbricks tools add ...` or a new `@tool` function in `my-agent/agent/tools/` |
| Gate a tool behind human approval | Add its name to `REQUIRE_APPROVAL` in `agent.py` |
| Change colours or branding | `my-agent/ui/brand.css`, the logo `ui/das-logo.png` and `ui/index.htm` |
| Link the social icons | Wrap the icons in `ui/index.htm` with your channel URLs |

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Opening the app URL shows an internal error and the logs say `ui/index.html does not exist` | A repo-level `*.html` ignore rule makes `databricks sync` skip the page. This project names the page `ui/index.htm` to avoid it. Keep that name. |
| `Package requires Python >=3.10` or `No matching distribution` | Your Python is too old. Use the `uv venv --python 3.12` step. |
| Deploy stops with *missing required user API scopes* | Re-run with `--allow-user-scope-update` once. Users may need to sign out and back in. |
| `ENDPOINT_NOT_FOUND` from the model | The model is not in your workspace. Run `agentbricks experimental models list` and change `MODEL`. |
| The agent prints `<function=...>` instead of using a tool | The model writes tool calls as text. Use `gpt-oss-120b`, Qwen3 or Llama 4 Maverick instead of Llama 3.3. |
| `system.ai.web_search` says unavailable | Web search is not enabled in every workspace. Remove the `web_search` block from `agent.toml`. |
| Genie or function tool returns permission denied | The signed-in user needs access to the Genie agent, SQL warehouse and the `rag_demo` schema. |
| Some traces fail to upload in the logs | A network issue reaching workspace storage from the app. Runs still work; traces for those runs may be missing. |

## Where the data lives

- **Session store and Memory store** are managed by Databricks. You can read them with the CLI
  (`agentbricks memory entries search ...`, `agentbricks sessions stores get ...`) or the Memory pane in the chat page.
  They are not tables in your catalog.
- **Traces** are in the MLflow experiment named in `agent.toml`.
- **Privacy in the UI:** the header shows only the profile avatar, and email addresses in the Events panel are masked.

## Clean up

```bash
agentbricks deployments delete agent-bricks-my-agent
```

This removes the app. Delete the stores and the MLflow experiment separately if you no longer need them.

---

## Frameworks and technologies used

| Layer | Technology | Role |
|---|---|---|
| Agent framework | **LangGraph** and **LangChain** (`create_agent`, human-in-the-loop middleware) | Runs the loop: model picks a tool, runs it, answers. Saves checkpoints and pauses for approval. |
| Model access | `databricks-langchain` (`ChatDatabricks`) through the **Databricks AI Gateway** | Calls `system.ai.gpt-oss-120b` using your Databricks login. No API keys. |
| Agent Bricks runtime | `databricks_agentkit` (`DurableAgentServer`) | `/api/invocations` endpoint with streaming, background runs and recovery. |
| Web server | **FastAPI**, **Uvicorn**, **Pydantic** | Serves the API and the chat page. |
| Tools | **MCP**, Unity Catalog AI toolkit, Genie conversation tools | Policy search function and the Bakehouse Genie agent. |
| State | Agent Bricks **Session store** and **Memory store** | Chat history and long-term memory. |
| Tracing | **MLflow** | Run and tool-call traces. |
| Platform | **Databricks Apps**, Databricks SDK and CLI | Hosting, authentication, deployment. |
| Front end | Plain **HTML, CSS, JavaScript** and `markdown-it` | The chat page. No build step. |
| Tooling | **uv**, **pytest**, the `agentbricks` CLI | Environment, tests, scaffold and deploy. |
