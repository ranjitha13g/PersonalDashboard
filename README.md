# 🏠 All-in-One Personal Dashboard

A fully-featured personal life dashboard built with **FastAPI**, **prefab-ui**, **FastMCP**, **Pydantic v2**, and **LLM Gateway V2**. It combines real-time weather, live news, SQLite-backed habit/task/goal tracking, spending analytics, and an AI assistant — all in one reactive web UI.

---

## Table of Contents

1. [Features](#features)
2. [Architecture Overview](#architecture-overview)
3. [Project Structure](#project-structure)
4. [Tech Stack & Tools](#tech-stack--tools)
5. [Pydantic v2 — How It's Used](#pydantic-v2--how-its-used)
6. [Prompt Evaluation System](#prompt-evaluation-system)
7. [LLM Gateway V2](#llm-gateway-v2)
8. [FastMCP Tools](#fastmcp-tools)
9. [Database Schema](#database-schema)
10. [External Data Sources](#external-data-sources)
11. [Setup & Installation](#setup--installation)
12. [Running the App](#running-the-app)
13. [API Reference](#api-reference)
14. [Environment Variables](#environment-variables)

---

## Features

| Tab | What it shows |
|-----|--------------|
| 🌐 **Life Dashboard** | Health metrics, finance summary (₹), productivity stats, social activity |
| 🌅 **Morning Briefing** | Bangalore weather, today's calendar events, clickable BBC news, tasks due today, habit tracker |
| 📊 **Weekly Retro** | Task completion chart, habit heatmap, spending breakdown (₹), LLM-generated narrative review |
| 🎯 **Goal Center** | Goal progress bars, milestones, deadlines, weekly deltas |
| ➕ **Add Data** | Forms to add habits, tasks, spending entries, goals, and calendar events — persisted to SQLite |

**AI Assistant** — a prompt bar on every tab lets you:
- Evaluate any prompt against an 8-criterion rubric (from `dashboard/promp_instructure.md`)
- Ask anything: general knowledge, coding help, or questions about your own dashboard data
- Choose the LLM provider (Gemini, Groq, Cerebras, NVIDIA, OpenRouter, GitHub Models, or auto)

---

## Architecture Overview

```
Browser
  │
  ▼
FastAPI (port 8000)          ←──── prefab-ui renders React HTML
  │
  ├── GET /                  Dashboard HTML (server-rendered)
  ├── POST /api/prompt        Prompt eval + LLM answer
  ├── POST /api/habits        Add habit
  ├── POST /api/tasks         Add task
  ├── POST /api/spending      Add spending
  ├── POST /api/goals         Add goal
  ├── POST /api/events        Add calendar event
  └── /mcp                   FastMCP HTTP endpoint
         │
         ▼
    LLM Gateway V2 (port 8100)
         │
         ├── Gemini
         ├── Groq
         ├── Cerebras
         ├── NVIDIA
         ├── OpenRouter
         └── GitHub Models
```

---

## Project Structure

```
session5/
├── dashboard/
│   ├── main.py              # FastAPI entry point, all routes
│   ├── models.py            # All Pydantic v2 domain models
│   ├── db.py                # Async SQLite CRUD (aiosqlite)
│   ├── data.py              # External data: Open-Meteo weather, BBC RSS news
│   ├── llm.py               # LLM Gateway V2 wrapper: prompt eval + Q&A
│   ├── tools.py             # FastMCP tool definitions
│   ├── dashboard.db         # SQLite database (auto-created)
│   └── ui/
│       ├── main_layout.py   # Full layout assembly: tabs, prompt bar, result cards
│       ├── life_dashboard.py
│       ├── morning_briefing.py
│       ├── weekly_retro.py
│       ├── goal_center.py
│       └── add_data.py      # Add Data forms (5th tab)
│   ├── promp_instructure.md # Prompt evaluation rubric (8 criteria)
│   └── README.md            # This file
│
├── llm_gatewayV2/           # LLM routing gateway (runs on port 8100)
│   ├── main.py
│   ├── client.py
│   ├── providers.py
│   ├── router.py
│   ├── cache.py
│   ├── schemas.py
│   └── requirements.txt
│
└── .env                     # API keys (see Environment Variables)
```

---

## Tech Stack & Tools

| Tool | Version | Purpose |
|------|---------|---------|
| **FastAPI** | ≥0.110 | Web framework, REST API, HTML serving |
| **uvicorn** | ≥0.27 | ASGI server |
| **prefab-ui** | 0.19.1 | Python DSL → React HTML (no JS required) |
| **FastMCP** | 3.2.4 | Model Context Protocol server for tool exposure |
| **Pydantic** | v2 | Data validation, serialisation, JSON schema generation |
| **aiosqlite** | latest | Async SQLite database access |
| **httpx** | ≥0.27 | Sync/async HTTP client for Open-Meteo and LLM gateway |
| **feedparser** | latest | RSS feed parsing for BBC News |
| **python-dotenv** | ≥1.0 | `.env` file loading for API keys |

### prefab-ui key patterns used

```python
# Context manager for components with children
with Select(name="llm_provider", value="auto"):
    SelectOption(label="✨ Gemini", value="gemini")

# Reactive state binding
Markdown("{{ prompt_md }}")          # renders state key as Markdown
Badge("{{ prompt_score }}/8")        # interpolates state value

# Conditional rendering
with If("prompt_loading"):
    Loader(variant="dots")

# Client-side tab switching (no round-trip)
with Tabs(value="🌐 Life Dashboard", variant="line"):
    with Tab(title="🌐 Life Dashboard"):
        ...

# HTTP actions from the browser
Button("Submit", on_click=[
    SetState("loading", True),
    Fetch("/api/prompt", method="POST", body={...},
          on_success=[SetState("result", RESULT.text)]),
])

# Clickable external links
Link("BBC Headline", href=item.url, target="_blank")
```

---

## Pydantic v2 — How It's Used

Pydantic v2 is the backbone of the entire data layer. Every domain object is a typed, validated model.

### Domain Models (`dashboard/models.py`)

```python
from pydantic import BaseModel, Field

class HealthMetrics(BaseModel):
    steps: int = 0
    sleep_hours: float = 0.0
    calories: int = 0
    heart_rate: int = 0
    weight_kg: float = 0.0
    hydration_ml: int = 0
    weekly_steps: list[int] = Field(default_factory=list)

class Goal(BaseModel):
    id: int = 0
    title: str
    target: float
    current: float = 0.0
    unit: str = ""
    deadline: str = ""
    milestones: list[Milestone] = Field(default_factory=list)

    @property
    def progress_pct(self) -> float:
        """Computed property — not stored in DB."""
        if self.target == 0:
            return 0.0
        return min(100.0, round(self.current / self.target * 100, 1))

    @property
    def days_left(self) -> int:
        if not self.deadline:
            return -1
        dl = datetime.strptime(self.deadline, "%Y-%m-%d").date()
        return max(0, (dl - date.today()).days)
```

**Key Pydantic features used:**

| Feature | Where | Purpose |
|---------|-------|---------|
| `BaseModel` | All domain models | Type validation + serialisation |
| `Field(default_factory=list)` | List fields | Safe mutable defaults |
| `Literal["low","medium","high"]` | `Task.priority` | Enum-style type constraint |
| `@property` | `Goal`, `PromptEvaluation` | Computed fields from stored data |
| `model_dump()` | DB layer, MCP tools | Convert model → dict for JSON/SQLite |
| `model_json_schema()` | LLM calls | Generate JSON schema for structured output |
| `PromptEvaluation(**parsed)` | LLM response parsing | Deserialise LLM JSON → typed model |

### API Request/Response Shapes

```python
class PromptRequest(BaseModel):
    prompt: str
    section: Literal["life", "morning", "weekly", "goals", "general"] = "general"
    provider: str = "auto"

class PromptResponse(BaseModel):
    evaluation: PromptEvaluation
    ui: dict
    message: str = ""
```

FastAPI automatically validates incoming JSON against `PromptRequest` and returns 422 if the payload is invalid.

### JSON Schema for Structured LLM Output

The LLM is forced to return valid structured JSON by passing an inline schema:

```python
schema = {
    "type": "object",
    "properties": {
        "explicit_reasoning": {"type": "boolean"},
        "structured_output": {"type": "boolean"},
        # ... 6 more boolean fields ...
        "overall_clarity": {"type": "string"},
    },
    "required": [...],
    "additionalProperties": False,
}

reply = _llm.chat(
    prompt=f"Evaluate this prompt:\n\n{prompt}",
    response_format={"type": "json_schema", "schema": schema, "name": "PromptEvaluation", "strict": True},
    temperature=0,
)
return PromptEvaluation(**reply["parsed"])
```

---

## Prompt Evaluation System

Every prompt submitted via the dashboard is evaluated against an 8-criterion rubric defined in `dashboard/promp_instructure.md`.

### The 8 Criteria

| # | Criterion | What is checked |
|---|-----------|----------------|
| 1 | **Explicit Reasoning** | Does the prompt ask the model to think step-by-step? |
| 2 | **Structured Output** | Does it enforce a predictable format (JSON, numbered steps)? |
| 3 | **Tool Separation** | Are reasoning steps clearly separated from tool/compute steps? |
| 4 | **Conversation Loop** | Could the prompt work in a multi-turn setting? |
| 5 | **Instructional Framing** | Are there examples or format templates provided? |
| 6 | **Internal Self-Checks** | Does it instruct the model to verify intermediate steps? |
| 7 | **Reasoning Type Awareness** | Does it tag reasoning types (arithmetic, logic, lookup)? |
| 8 | **Fallbacks / Error Handling** | What to do when uncertain or a tool fails? |

### How Evaluation Works

```
User submits prompt
        │
        ▼
POST /api/prompt
        │
        ├── evaluate_prompt(prompt, provider)    ← llm.py
        │       │
        │       ├── Read rubric from promp_instructure.md
        │       ├── Build system prompt with rubric + JSON schema
        │       ├── Call LLM Gateway V2 with response_format=json_schema
        │       ├── Parse response → PromptEvaluation model
        │       └── Return 8 boolean flags + overall_clarity string
        │
        ├── _load_all_data()                     ← load DB + external data
        │
        └── answer_dashboard_query(prompt, context, provider)
                │
                ├── Build compact dashboard context summary
                ├── Call LLM with context in <dashboard_context> tags
                └── Return Markdown-formatted answer
```

### Score Calculation

```python
class PromptEvaluation(BaseModel):
    explicit_reasoning: bool = False
    structured_output: bool = False
    # ... 6 more ...

    @property
    def score(self) -> int:
        """Number of True criteria (max 8)."""
        return sum([
            self.explicit_reasoning, self.structured_output,
            self.tool_separation, self.conversation_loop,
            self.instructional_framing, self.internal_self_checks,
            self.reasoning_type_awareness, self.fallbacks,
        ])
```

The score is displayed as `X/8` with colour coding:
- `score >= 6` → green (success)
- `score >= 3` → amber (warning)  
- `score < 3` → red (destructive)

---

## LLM Gateway V2

The gateway (`llm_gatewayV2/`) is a provider-agnostic LLM router that runs on **port 8100**. The dashboard connects to it via `llm_gatewayV2/client.py`.

### Supported Providers

| Provider | Key env var | Notes |
|----------|------------|-------|
| `gemini` | `GEMINI_API_KEY` | Google Gemini Pro |
| `groq` | `GROQ_API_KEY` | Llama 3, Mixtral via Groq |
| `cerebras` | `CEREBRAS_API_KEY` | Ultra-fast inference |
| `nvidia` | `NVIDIA_API_KEY` | NVIDIA NIM models |
| `openrouter` | `OPENROUTER_API_KEY` | 200+ models |
| `github` | `GITHUB_TOKEN` | GitHub Models (GPT-4o etc.) |
| `ollama` | _(none)_ | Local models via Ollama |
| `auto` | _(any)_ | Gateway picks best available |

### How the Dashboard Uses It

```python
from llm_gatewayV2.client import LLM

_llm = LLM()  # connects to http://localhost:8100

# Structured output (prompt evaluation)
reply = _llm.chat(
    prompt="Evaluate this prompt: ...",
    system=rubric_system_prompt,
    response_format={"type": "json_schema", "schema": schema, "strict": True},
    temperature=0,
    max_tokens=512,
    provider="gemini",   # optional — gateway picks if omitted
)
result = PromptEvaluation(**reply["parsed"])

# Free-form answer (AI assistant)
reply = _llm.chat(
    prompt=user_msg,
    system="You are a helpful assistant...",
    temperature=0.5,
    max_tokens=800,
)
answer = reply["text"]
```

---

## FastMCP Tools

The dashboard exposes all its data operations as [MCP](https://modelcontextprotocol.io) tools via **FastMCP**, mounted at `/mcp`. Any MCP-compatible client (Claude Desktop, custom agents) can call these tools directly.

### Available Tools

| Tool | Description |
|------|-------------|
| `get_weather(city)` | Current weather + 5-day forecast from Open-Meteo |
| `get_news(category, limit)` | BBC RSS headlines (top, world, tech, science, business) |
| `get_habits()` | All habits with streak and today's completion status |
| `add_habit(name, goal)` | Create a new tracked habit |
| `log_habit(habit_id, completed)` | Mark a habit done/skipped for today |
| `get_tasks(done)` | List tasks (filter by completion status) |
| `add_task(title, due_date, priority)` | Create a new task |
| `complete_task(task_id)` | Mark a task as done |
| `get_goals()` | All goals with progress |
| `add_goal(title, target, unit, deadline)` | Create a new goal |
| `update_goal_progress(goal_id, current)` | Update goal's current value |
| `get_spending(month)` | Spending entries (optional month filter) |
| `add_spending(category, amount, description)` | Log a spending entry |
| `get_events(date)` | Calendar events (optional date filter) |
| `add_event(title, start, end, location)` | Create a calendar event |

### Example

```python
# In dashboard/tools.py
from fastmcp import FastMCP

mcp = FastMCP("Personal Dashboard")

@mcp.tool
async def add_task(title: str, due_date: str = "", priority: str = "medium") -> dict:
    """Add a new task."""
    return await db.add_task(title, due_date, priority)

# Mounted in main.py
app.mount("/mcp", mcp.http_app())
```

MCP endpoint: `http://localhost:8000/mcp`

---

## Database Schema

SQLite database at `dashboard/dashboard.db`, managed by `aiosqlite`. Auto-created with seed data on first run.

```sql
CREATE TABLE habits (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    goal        TEXT DEFAULT '',
    streak      INTEGER DEFAULT 0,
    done_today  INTEGER DEFAULT 0,
    created_at  TEXT DEFAULT ''
);

CREATE TABLE habit_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id    INTEGER NOT NULL REFERENCES habits(id),
    log_date    TEXT NOT NULL,
    completed   INTEGER DEFAULT 1
);

CREATE TABLE tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    due_date    TEXT DEFAULT '',
    priority    TEXT DEFAULT 'medium',  -- low / medium / high
    done        INTEGER DEFAULT 0,
    created_at  TEXT DEFAULT ''
);

CREATE TABLE goals (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT NOT NULL,
    description  TEXT DEFAULT '',
    target       REAL NOT NULL,
    current      REAL DEFAULT 0,
    unit         TEXT DEFAULT '',
    deadline     TEXT DEFAULT '',
    milestones   TEXT DEFAULT '[]',    -- JSON array
    weekly_delta REAL DEFAULT 0
);

CREATE TABLE spending (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    category    TEXT NOT NULL,
    amount      REAL NOT NULL,
    description TEXT DEFAULT '',
    date        TEXT DEFAULT ''
);

CREATE TABLE calendar_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    start_time  TEXT DEFAULT '',
    end_time    TEXT DEFAULT '',
    location    TEXT DEFAULT '',
    description TEXT DEFAULT ''
);
```

---

## External Data Sources

### Weather — Open-Meteo

Free, no API key required.

```python
# 1. Geocode city name
GET https://geocoding-api.open-meteo.com/v1/search?name=Bangalore&count=1

# 2. Fetch weather
GET https://api.open-meteo.com/v1/forecast
    ?latitude=12.97&longitude=77.59
    &current=temperature_2m,apparent_temperature,weathercode,...
    &daily=weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum
    &timezone=auto
```

Default city: **Bangalore**. Change by passing `city=` to `get_weather()`.

### News — BBC RSS

Free, no API key required.

```python
_FEEDS = {
    "top":        "http://feeds.bbci.co.uk/news/rss.xml",
    "world":      "http://feeds.bbci.co.uk/news/world/rss.xml",
    "technology": "http://feeds.bbci.co.uk/news/technology/rss.xml",
    "science":    "http://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
    "business":   "http://feeds.bbci.co.uk/news/business/rss.xml",
}
```

Each news item has `headline`, `source`, `url` (clickable link opens in new tab), `summary`, and `published_at`.

---

## Setup & Installation

### Prerequisites

- Python 3.11+
- API keys for at least one LLM provider (see [Environment Variables](#environment-variables))

### 1. Clone / navigate to the project

```powershell
cd "C:\Users\rrv\OneDrive - Infoblox Inc\Desktop\eag\session5"
```

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dashboard dependencies

```powershell
pip install fastapi "uvicorn[standard]" prefab-ui fastmcp pydantic aiosqlite httpx feedparser python-dotenv
```

### 4. Install LLM Gateway V2 dependencies

```powershell
pip install -r llm_gatewayV2\requirements.txt
```

### 5. Create `.env` file

```powershell
New-Item .env
```

Add your API keys (see [Environment Variables](#environment-variables)).

---

## Running the App

### Start LLM Gateway V2 (terminal 1)

```powershell
cd "C:\Users\rrv\OneDrive - Infoblox Inc\Desktop\eag\session5\llm_gatewayV2"
python main.py
# Runs on http://localhost:8100
```

Or on Linux/Mac:

```bash
cd llm_gatewayV2 && bash run.sh
```

### Start the Dashboard (terminal 2)

```powershell
cd "C:\Users\rrv\OneDrive - Infoblox Inc\Desktop\eag\session5"
python dashboard/main.py
# Runs on http://localhost:8000
```

Open **http://localhost:8000** in your browser.

> **Note:** The dashboard auto-detects if the LLM Gateway is already running and will attempt to start it if not. However, starting both manually in separate terminals is recommended.

### Verify MCP endpoint

```powershell
curl http://localhost:8000/mcp
```

---

## API Reference

### `GET /`
Returns the full dashboard HTML (server-rendered prefab-ui).

### `POST /api/prompt`
Evaluates a prompt and returns an LLM answer.

**Request body (JSON):**
```json
{
  "prompt": "Explain the trade-off between exploration and exploitation in RL",
  "section": "general",
  "provider": "gemini"
}
```

**Response:**
```json
{
  "score": 3,
  "markdown": "## Prompt Evaluation\n\n...",
  "answer": "## Exploration vs Exploitation\n\n...",
  "explicit_reasoning": false,
  "structured_output": false,
  "tool_separation": false,
  "conversation_loop": false,
  "instructional_framing": true,
  "internal_self_checks": false,
  "reasoning_type_awareness": false,
  "fallbacks": false,
  "overall_clarity": "Clear question but lacks structured output requirements."
}
```

### `POST /api/habits?name=<name>&goal=<goal>`
Add a new habit.

### `POST /api/habits/{habit_id}/log?completed=true`
Log habit completion for today.

### `POST /api/tasks?title=<title>&due_date=<date>&priority=<low|medium|high>`
Add a new task.

### `POST /api/tasks/{task_id}/complete`
Mark a task as done.

### `POST /api/goals?title=<title>&target=<number>&unit=<unit>&deadline=<date>`
Add a new goal.

### `POST /api/goals/{goal_id}/progress?current=<number>`
Update goal progress.

### `POST /api/spending?category=<cat>&amount=<number>&description=<desc>`
Log a spending entry.

### `POST /api/events?title=<title>&start_time=<datetime>&end_time=<datetime>&location=<loc>`
Add a calendar event.

---

## Environment Variables

Create a `.env` file in the project root:

```env
# Required: at least one provider key
GEMINI_API_KEY=your_gemini_key_here
GROQ_API_KEY=your_groq_key_here
CEREBRAS_API_KEY=your_cerebras_key_here
NVIDIA_API_KEY=your_nvidia_key_here
OPENROUTER_API_KEY=your_openrouter_key_here
GITHUB_TOKEN=your_github_pat_here

# Optional: Ollama runs locally, no key needed
# OLLAMA_BASE_URL=http://localhost:11434
```

Get free API keys:
- **Gemini**: [aistudio.google.com](https://aistudio.google.com)
- **Groq**: [console.groq.com](https://console.groq.com)
- **Cerebras**: [cloud.cerebras.ai](https://cloud.cerebras.ai)
- **NVIDIA**: [build.nvidia.com](https://build.nvidia.com)
- **OpenRouter**: [openrouter.ai](https://openrouter.ai)
- **GitHub Models**: [github.com/marketplace/models](https://github.com/marketplace/models)
