"""All-in-One Personal Dashboard — FastAPI entry point.

Start with:
    python dashboard/main.py

Then open http://localhost:8000 in your browser.
LLM Gateway V2 must be running on port 8100 (started separately).
"""
from __future__ import annotations
import asyncio
import subprocess
import sys
import time
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Literal, Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

# ── Path setup ────────────────────────────────────────────────────────────────
_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from dotenv import load_dotenv
load_dotenv(_ROOT / ".env")

from dashboard import db
from dashboard.models import (
    PromptRequest, PromptEvaluation,
    HealthMetrics, FinanceData, ProductivityData,
    Goal, Habit, Task, SpendingItem, CalendarEvent,
)
from dashboard.tools import mcp
from dashboard.ui.main_layout import build_full_dashboard

# ── Gateway health check ──────────────────────────────────────────────────────
_GATEWAY_URL = "http://localhost:8100"
_gateway_proc: Optional[subprocess.Popen] = None


def _is_gateway_running() -> bool:
    try:
        r = httpx.get(f"{_GATEWAY_URL}/v1/providers", timeout=2)
        return r.status_code == 200
    except Exception:
        return False


def _start_gateway() -> None:
    """Auto-start LLM Gateway V2 if it is not already running."""
    global _gateway_proc
    if _is_gateway_running():
        print("[dashboard] LLM Gateway V2 already running on port 8100")
        return
    gateway_main = _ROOT / "llm_gatewayV2" / "main.py"
    if not gateway_main.exists():
        print("[dashboard] WARNING: llm_gatewayV2/main.py not found; LLM features will fail")
        return
    print("[dashboard] Starting LLM Gateway V2 …")
    _gateway_proc = subprocess.Popen(
        [sys.executable, str(gateway_main)],
        cwd=str(_ROOT / "llm_gatewayV2"),
    )
    # Wait up to 8 seconds for gateway to come up
    for _ in range(16):
        time.sleep(0.5)
        if _is_gateway_running():
            print("[dashboard] LLM Gateway V2 ready on port 8100")
            return
    print("[dashboard] WARNING: Gateway may not be ready yet; proceeding anyway")


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.init_db()
    _start_gateway()
    yield
    if _gateway_proc:
        _gateway_proc.terminate()


# ── FastAPI + FastMCP ─────────────────────────────────────────────────────────
app = FastAPI(title="All-in-One Personal Dashboard", lifespan=lifespan)
app.mount("/mcp", mcp.http_app())


# ── Data helpers ──────────────────────────────────────────────────────────────

async def _load_all_data(tab: str = "life") -> dict:
    """Load all data needed for the dashboard in parallel."""
    from concurrent.futures import ThreadPoolExecutor
    import asyncio

    loop = asyncio.get_event_loop()

    # Async DB calls (run concurrently)
    habits_raw, tasks_raw, goals_raw, spending_raw, events_raw = await asyncio.gather(
        db.get_habits(),
        db.get_tasks(),
        db.get_goals(),
        db.get_spending(),
        db.get_calendar_events(date.today().isoformat()),
    )

    # Convert to domain models
    habits = [Habit(**h) for h in habits_raw]
    tasks = [Task(**t) for t in tasks_raw]
    goals = []
    for g in goals_raw:
        ms_raw = g.get("milestones", [])
        from dashboard.models import Milestone
        milestones = [Milestone(**m) if isinstance(m, dict) else m for m in ms_raw]
        goals.append(Goal(**{**g, "milestones": milestones}))
    spending = [SpendingItem(**s) for s in spending_raw]
    events = [CalendarEvent(**e) for e in events_raw]

    # External data (CPU-bound sync calls — run in thread pool)
    executor = ThreadPoolExecutor(max_workers=2)
    if tab in ("morning", "life"):
        from dashboard.data import get_weather, get_news
        weather_future = loop.run_in_executor(executor, get_weather, "Bangalore")
        news_future = loop.run_in_executor(executor, get_news, "top", 5)
        weather, news_items = await asyncio.gather(weather_future, news_future)
    else:
        from dashboard.models import WeatherData, NewsItem
        weather = WeatherData()
        news_items = []

    # LLM-simulated data (run in thread pool to not block event loop)
    if tab in ("life",):
        from dashboard.llm import generate_health_data, generate_finance_data, generate_productivity_data
        health_future = loop.run_in_executor(executor, generate_health_data)
        finance_future = loop.run_in_executor(executor, generate_finance_data)
        productivity_future = loop.run_in_executor(executor, generate_productivity_data)
        health, finance, productivity = await asyncio.gather(health_future, finance_future, productivity_future)
    else:
        from dashboard.llm import generate_health_data, generate_finance_data, generate_productivity_data
        health = HealthMetrics(
            steps=8432, sleep_hours=7.2, calories=2100, heart_rate=72,
            weight_kg=75.0, hydration_ml=1800,
            weekly_steps=[7200, 9100, 8400, 6500, 10200, 7800, 8432],
        )
        finance = FinanceData(
            income=5000.0, expenses=3200.0, savings=1800.0,
            budget_by_category={"Food": 600, "Rent": 1500, "Transport": 150, "Entertainment": 100, "Health": 100, "Shopping": 200, "Utilities": 200},
            actual_by_category={"Food": 650, "Rent": 1500, "Transport": 120, "Entertainment": 180, "Health": 90, "Shopping": 320, "Utilities": 190},
            monthly_spending=[
                {"month": "Dec", "amount": 3100}, {"month": "Jan", "amount": 3300},
                {"month": "Feb", "amount": 2900}, {"month": "Mar", "amount": 3400},
                {"month": "Apr", "amount": 3150}, {"month": "May", "amount": 3200},
            ],
        )
        from dashboard.models import ProductivityData
        productivity = ProductivityData(
            tasks_done=6, tasks_pending=4, meetings=3, focus_hours=4.5,
            daily_tasks=[
                {"day": "Mon", "done": 5, "pending": 2}, {"day": "Tue", "done": 7, "pending": 1},
                {"day": "Wed", "done": 4, "pending": 3}, {"day": "Thu", "done": 6, "pending": 2},
                {"day": "Fri", "done": 8, "pending": 0}, {"day": "Sat", "done": 2, "pending": 1},
                {"day": "Sun", "done": 1, "pending": 0},
            ],
        )

    from dashboard.data import get_social_data
    social = get_social_data()

    executor.shutdown(wait=False)

    return {
        "habits": habits, "tasks": tasks, "goals": goals,
        "spending": spending, "events": events,
        "weather": weather, "news": news_items,
        "health": health, "finance": finance,
        "productivity": productivity, "social": social,
    }


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main dashboard HTML."""
    d = await _load_all_data("life")
    prefab_app = build_full_dashboard(
        active_tab="life",
        **d,
        evaluation=None,
        weekly_analysis="",
    )
    return HTMLResponse(prefab_app.html())


@app.get("/tab/{tab_name}", response_class=HTMLResponse)
async def get_tab(tab_name: Literal["life", "morning", "weekly", "goals"]):
    """Serve a specific tab as full HTML page."""
    d = await _load_all_data(tab_name)
    prefab_app = build_full_dashboard(
        active_tab=tab_name,
        **d,
        evaluation=None,
        weekly_analysis="",
    )
    return HTMLResponse(prefab_app.html())


@app.get("/api/section/{name}")
async def api_section(name: str):
    """Return section data as PrefabApp JSON for dynamic tab switching."""
    allowed = {"life", "morning", "weekly", "goals"}
    if name not in allowed:
        raise HTTPException(status_code=404, detail=f"Unknown section: {name}")
    d = await _load_all_data(name)
    prefab_app = build_full_dashboard(
        active_tab=name,
        **d,
        evaluation=None,
        weekly_analysis="",
    )
    return JSONResponse(prefab_app.to_json())


@app.post("/api/prompt")
async def api_prompt(body: PromptRequest):
    """Evaluate prompt, answer it using dashboard context, return both as Markdown."""
    from concurrent.futures import ThreadPoolExecutor
    import asyncio
    import functools

    loop = asyncio.get_event_loop()
    executor = ThreadPoolExecutor(max_workers=3)
    provider = body.provider if body.provider and body.provider != "auto" else "auto"

    from dashboard.llm import evaluate_prompt as _eval, generate_weekly_analysis, answer_dashboard_query

    # Step 1: Load DB context (habits, tasks, goals, spending) in parallel with eval
    section = body.section if body.section != "general" else "life"
    eval_fn = functools.partial(_eval, body.prompt, provider)

    context_task = asyncio.create_task(_load_all_data(section))
    eval_future = loop.run_in_executor(executor, eval_fn)

    evaluation, d = await asyncio.gather(
        asyncio.wrap_future(eval_future),
        context_task,
    )

    # Step 2: Weekly analysis (if weekly tab)
    weekly_analysis = ""
    if body.section == "weekly":
        week_data = {
            "tasks_completed": sum(1 for t in d["tasks"] if t.done),
            "tasks_total": len(d["tasks"]),
            "habits_completed": sum(1 for h in d["habits"] if h.done_today),
            "habits_total": len(d["habits"]),
            "total_spending": sum(s.amount for s in d["spending"]),
            "user_question": body.prompt,
        }
        wa_fn = functools.partial(generate_weekly_analysis, week_data, provider)
        weekly_analysis = await loop.run_in_executor(executor, wa_fn)

    # Step 3: Answer the actual user query using real dashboard data
    answer_fn = functools.partial(answer_dashboard_query, body.prompt, d, provider)
    answer = await loop.run_in_executor(executor, answer_fn)

    executor.shutdown(wait=False)

    # ── Build evaluation markdown ─────────────────────────────────────────────
    criteria_labels = {
        "explicit_reasoning": "Explicit Reasoning",
        "structured_output": "Structured Output",
        "tool_separation": "Tool Separation",
        "conversation_loop": "Conversation Loop",
        "instructional_framing": "Instructional Framing",
        "internal_self_checks": "Self-Checks",
        "reasoning_type_awareness": "Reasoning Awareness",
        "fallbacks": "Error Fallbacks",
    }
    ev = evaluation.model_dump()
    score = evaluation.score
    eval_lines = [f"**Prompt Evaluation — {score}/8 criteria met**\n"]
    for field, label in criteria_labels.items():
        tick = "✅" if ev[field] else "❌"
        eval_lines.append(f"{tick} {label}")
    eval_lines.append(f"\n💬 **Clarity:** {ev['overall_clarity']}")
    provider_used = provider if provider != "auto" else "auto (gateway default)"
    eval_lines.append(f"\n_Provider: {provider_used}_")

    # ── Build answer markdown ─────────────────────────────────────────────────
    answer_md = answer
    if weekly_analysis:
        answer_md = f"{answer_md}\n\n---\n### 📊 Weekly Analysis\n{weekly_analysis}"

    return JSONResponse({
        "score": score,
        "max_score": 8,
        "clarity": ev["overall_clarity"],
        "markdown": "\n".join(eval_lines),
        "answer": answer_md,
        "weekly_analysis": weekly_analysis,
        **{k: ev[k] for k in criteria_labels},
    })


# ── CRUD REST endpoints (for direct use / testing) ───────────────────────────

@app.get("/api/habits")
async def list_habits():
    return await db.get_habits()

@app.post("/api/habits")
async def create_habit(name: str, goal: str = ""):
    return await db.add_habit(name, goal)

@app.post("/api/habits/{habit_id}/log")
async def log_habit(habit_id: int, completed: bool = True):
    return await db.log_habit(habit_id, completed)

@app.get("/api/tasks")
async def list_tasks(done: Optional[bool] = None):
    return await db.get_tasks(done)

@app.post("/api/tasks")
async def create_task(title: str, due_date: str = "", priority: str = "medium"):
    return await db.add_task(title, due_date, priority)

@app.post("/api/tasks/{task_id}/complete")
async def complete_task(task_id: int):
    return await db.complete_task(task_id)

@app.get("/api/goals")
async def list_goals():
    return await db.get_goals()

@app.post("/api/goals")
async def create_goal(title: str, target: float, unit: str = "", deadline: str = "", description: str = ""):
    return await db.add_goal(title, target, 0.0, unit, deadline, description)

@app.post("/api/goals/{goal_id}/progress")
async def update_progress(goal_id: int, current: float):
    return await db.update_goal_progress(goal_id, current)

@app.get("/api/spending")
async def list_spending(month: str = ""):
    return await db.get_spending(month if month else None)

@app.post("/api/spending")
async def create_spending(category: str, amount: float, description: str = ""):
    return await db.add_spending(category, amount, description)

@app.get("/api/events")
async def list_events(event_date: str = ""):
    return await db.get_calendar_events(event_date if event_date else None)

@app.post("/api/events")
async def create_event(title: str, start_time: str, end_time: str,
                       location: str = "", description: str = ""):
    return await db.add_calendar_event(title, start_time, end_time, location, description)


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*60)
    print("  🏠 All-in-One Personal Dashboard")
    print("  http://localhost:8000")
    print("  MCP tools: http://localhost:8000/mcp")
    print("="*60 + "\n")
    uvicorn.run(
        "dashboard.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        app_dir=str(_ROOT),
    )
