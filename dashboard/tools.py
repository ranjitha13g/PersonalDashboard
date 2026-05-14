"""FastMCP tool definitions for the Personal Dashboard.

Exposes all CRUD operations and LLM tools via MCP protocol.
Mount with: app.mount("/mcp", mcp.http_app())
"""
from __future__ import annotations
import asyncio
from typing import Optional
from fastmcp import FastMCP
from dashboard import db, data as ext_data
from dashboard.models import (
    Habit, Task, Goal, SpendingItem, CalendarEvent,
    WeatherData, NewsItem, PromptEvaluation,
)

mcp = FastMCP("Personal Dashboard")


# ── Weather ───────────────────────────────────────────────────────────────────

@mcp.tool
def get_weather(city: str = "Bangalore") -> dict:
    """Get current weather and 5-day forecast for a city."""
    loop = asyncio.get_event_loop()
    result = ext_data.get_weather(city)
    return result.model_dump()


# ── News ──────────────────────────────────────────────────────────────────────

@mcp.tool
def get_news(category: str = "top", limit: int = 5) -> list[dict]:
    """Get latest news headlines. Category: top, world, technology, science, business."""
    items = ext_data.get_news(category, limit)
    return [i.model_dump() for i in items]


# ── Habits ────────────────────────────────────────────────────────────────────

@mcp.tool
async def get_habits() -> list[dict]:
    """Get all tracked habits with streak and done-today status."""
    return await db.get_habits()


@mcp.tool
async def add_habit(name: str, goal: str = "") -> dict:
    """Add a new habit to track.
    
    Args:
        name: The habit name (e.g. "Morning Run")
        goal: Description of the habit goal (e.g. "Run 5km daily")
    """
    return await db.add_habit(name, goal)


@mcp.tool
async def log_habit(habit_id: int, completed: bool = True) -> dict:
    """Log a habit as completed or skipped for today.
    
    Args:
        habit_id: The ID of the habit to log
        completed: True if completed, False if skipped
    """
    return await db.log_habit(habit_id, completed)


# ── Tasks ─────────────────────────────────────────────────────────────────────

@mcp.tool
async def get_tasks(done: Optional[bool] = None) -> list[dict]:
    """Get tasks. Pass done=False for pending, done=True for completed, or None for all."""
    return await db.get_tasks(done)


@mcp.tool
async def add_task(title: str, due_date: str = "", priority: str = "medium") -> dict:
    """Add a new task.
    
    Args:
        title: Task description
        due_date: Due date in YYYY-MM-DD format (optional)
        priority: low, medium, or high
    """
    return await db.add_task(title, due_date, priority)


@mcp.tool
async def complete_task(task_id: int) -> dict:
    """Mark a task as completed.
    
    Args:
        task_id: The ID of the task to complete
    """
    return await db.complete_task(task_id)


# ── Goals ─────────────────────────────────────────────────────────────────────

@mcp.tool
async def get_goals() -> list[dict]:
    """Get all goals with progress, milestones, and deadline countdown."""
    return await db.get_goals()


@mcp.tool
async def add_goal(title: str, target: float, unit: str = "",
                   deadline: str = "", description: str = "",
                   current: float = 0.0) -> dict:
    """Add a new goal to track.
    
    Args:
        title: Goal name (e.g. "Run a 5K")
        target: Target value (e.g. 5.0)
        unit: Unit of measurement (e.g. "km", "books", "USD")
        deadline: Deadline in YYYY-MM-DD format
        description: Optional longer description
        current: Current progress value
    """
    return await db.add_goal(title, target, current, unit, deadline, description)


@mcp.tool
async def update_goal_progress(goal_id: int, current: float) -> dict:
    """Update progress on a goal.
    
    Args:
        goal_id: The ID of the goal to update
        current: The new current progress value
    """
    return await db.update_goal_progress(goal_id, current)


# ── Spending ──────────────────────────────────────────────────────────────────

@mcp.tool
async def get_spending(month: str = "") -> list[dict]:
    """Get spending records. Pass month as YYYY-MM to filter (e.g. '2026-05')."""
    return await db.get_spending(month if month else None)


@mcp.tool
async def add_spending(category: str, amount: float,
                       description: str = "", date: str = "") -> dict:
    """Add a spending record.
    
    Args:
        category: Category (Food, Transport, Health, etc.)
        amount: Amount in USD
        description: Optional description
        date: Date in YYYY-MM-DD format (defaults to today)
    """
    return await db.add_spending(category, amount, description, date)


# ── Calendar ──────────────────────────────────────────────────────────────────

@mcp.tool
async def get_calendar_events(date: str = "") -> list[dict]:
    """Get calendar events. Pass date as YYYY-MM-DD to filter."""
    return await db.get_calendar_events(date if date else None)


@mcp.tool
async def add_calendar_event(title: str, start_time: str, end_time: str,
                              location: str = "", description: str = "") -> dict:
    """Add a calendar event.
    
    Args:
        title: Event title
        start_time: ISO datetime e.g. '2026-05-15T09:00:00'
        end_time: ISO datetime e.g. '2026-05-15T10:00:00'
        location: Optional location
        description: Optional description
    """
    return await db.add_calendar_event(title, start_time, end_time, location, description)


# ── LLM Tools ────────────────────────────────────────────────────────────────

@mcp.tool
def evaluate_prompt(prompt: str) -> dict:
    """Evaluate a prompt against structured reasoning criteria.
    
    Returns scores for: explicit_reasoning, structured_output, tool_separation,
    conversation_loop, instructional_framing, internal_self_checks,
    reasoning_type_awareness, fallbacks, and overall_clarity.
    """
    from dashboard.llm import evaluate_prompt as _eval
    result = _eval(prompt)
    return result.model_dump()


@mcp.tool
async def analyze_week() -> str:
    """Generate a narrative weekly retrospective based on this week's data."""
    from dashboard.llm import generate_weekly_analysis
    tasks = await db.get_tasks()
    habits = await db.get_habits()
    spending = await db.get_spending()
    done_tasks = sum(1 for t in tasks if t.get("done"))
    habits_completed = sum(1 for h in habits if h.get("done_today"))
    total_spending = sum(s.get("amount", 0) for s in spending)
    week_data = {
        "tasks_completed": done_tasks,
        "tasks_total": len(tasks),
        "habits_completed_today": habits_completed,
        "habits_total": len(habits),
        "total_spending_usd": total_spending,
    }
    return generate_weekly_analysis(week_data)
