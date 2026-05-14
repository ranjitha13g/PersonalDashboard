"""Async SQLite database layer for the Personal Dashboard.

Tables: habits, habit_logs, tasks, goals, spending, calendar_events.
"""
from __future__ import annotations
import aiosqlite
import asyncio
from datetime import date, datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "dashboard.db"

CREATE_SQL = """
CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    goal TEXT DEFAULT '',
    streak INTEGER DEFAULT 0,
    done_today INTEGER DEFAULT 0,
    created_at TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS habit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id INTEGER NOT NULL,
    log_date TEXT NOT NULL,
    completed INTEGER DEFAULT 1,
    FOREIGN KEY (habit_id) REFERENCES habits(id)
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    due_date TEXT DEFAULT '',
    priority TEXT DEFAULT 'medium',
    done INTEGER DEFAULT 0,
    created_at TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    target REAL NOT NULL,
    current REAL DEFAULT 0,
    unit TEXT DEFAULT '',
    deadline TEXT DEFAULT '',
    milestones TEXT DEFAULT '[]',
    weekly_delta REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS spending (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    amount REAL NOT NULL,
    description TEXT DEFAULT '',
    date TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS calendar_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    start_time TEXT DEFAULT '',
    end_time TEXT DEFAULT '',
    location TEXT DEFAULT '',
    description TEXT DEFAULT ''
);
"""


async def init_db() -> None:
    """Create tables and seed sample data on first run."""
    async with aiosqlite.connect(DB_PATH) as db:
        for stmt in CREATE_SQL.strip().split(";"):
            stmt = stmt.strip()
            if stmt:
                await db.execute(stmt)
        await db.commit()

        # Seed only if empty
        async with db.execute("SELECT COUNT(*) FROM habits") as cur:
            count = (await cur.fetchone())[0]

        if count == 0:
            today = date.today().isoformat()
            now = datetime.now().isoformat(timespec="seconds")

            # Habits
            habits = [
                ("Morning Exercise", "30 min daily workout", 5, 1),
                ("Read Books", "Read 20 pages per day", 12, 0),
                ("Meditation", "10 min mindfulness session", 3, 1),
                ("Drink Water", "8 glasses per day", 7, 1),
                ("Evening Walk", "Walk 20 min after dinner", 2, 0),
            ]
            for name, goal, streak, done in habits:
                await db.execute(
                    "INSERT INTO habits (name, goal, streak, done_today, created_at) VALUES (?,?,?,?,?)",
                    (name, goal, streak, done, now),
                )

            # Tasks
            tasks = [
                ("Review Q2 report", today, "high", 0),
                ("Team standup", today, "medium", 1),
                ("Update project docs", today, "low", 0),
                ("Send weekly update email", today, "high", 0),
                ("Code review for PR #42", today, "medium", 0),
                ("Buy groceries", today, "low", 1),
                ("Call dentist", "2026-05-20", "medium", 0),
                ("Gym session", today, "medium", 1),
            ]
            for title, due, prio, done in tasks:
                await db.execute(
                    "INSERT INTO tasks (title, due_date, priority, done, created_at) VALUES (?,?,?,?,?)",
                    (title, due, prio, done, now),
                )

            # Goals
            import json
            goals = [
                ("Run a 5K", "Complete a 5K run without stopping", 5.0, 2.3, "km",
                 "2026-08-01",
                 json.dumps([
                     {"label": "Run 1 km", "target": 1.0, "done": True},
                     {"label": "Run 2 km", "target": 2.0, "done": True},
                     {"label": "Run 3 km", "target": 3.0, "done": False},
                     {"label": "Full 5 km", "target": 5.0, "done": False},
                 ]), 0.3),
                ("Save Emergency Fund", "3 months of expenses", 15000.0, 8500.0, "USD",
                 "2026-12-31",
                 json.dumps([
                     {"label": "$2,500 saved", "target": 2500.0, "done": True},
                     {"label": "$5,000 saved", "target": 5000.0, "done": True},
                     {"label": "$10,000 saved", "target": 10000.0, "done": False},
                     {"label": "Goal reached", "target": 15000.0, "done": False},
                 ]), 500.0),
                ("Learn Spanish", "Complete B1 level", 100.0, 38.0, "lessons",
                 "2026-10-01",
                 json.dumps([
                     {"label": "A1 complete", "target": 25.0, "done": True},
                     {"label": "A2 complete", "target": 50.0, "done": False},
                     {"label": "B1 complete", "target": 100.0, "done": False},
                 ]), 3.0),
                ("Read 24 Books", "Read 2 books per month", 24.0, 9.0, "books",
                 "2026-12-31",
                 json.dumps([
                     {"label": "6 books done", "target": 6.0, "done": True},
                     {"label": "12 books done", "target": 12.0, "done": False},
                     {"label": "18 books done", "target": 18.0, "done": False},
                     {"label": "24 books done", "target": 24.0, "done": False},
                 ]), 1.0),
            ]
            for row in goals:
                await db.execute(
                    "INSERT INTO goals (title, description, target, current, unit, deadline, milestones, weekly_delta) VALUES (?,?,?,?,?,?,?,?)",
                    row,
                )

            # Spending
            spending = [
                ("Food", 85.50, "Weekly groceries", today),
                ("Transport", 45.00, "Monthly metro pass", today),
                ("Entertainment", 15.99, "Netflix subscription", today),
                ("Food", 32.00, "Restaurant lunch", today),
                ("Health", 25.00, "Gym supplement", today),
                ("Shopping", 120.00, "New shirt + jeans", today),
                ("Utilities", 90.00, "Electricity bill", today),
                ("Food", 18.50, "Coffee shop x5", today),
            ]
            for cat, amt, desc, dt in spending:
                await db.execute(
                    "INSERT INTO spending (category, amount, description, date) VALUES (?,?,?,?)",
                    (cat, amt, desc, dt),
                )

            # Calendar events (today)
            events = [
                ("Team Standup", f"{today}T09:00:00", f"{today}T09:30:00", "Zoom", "Daily sync"),
                ("Product Review", f"{today}T11:00:00", f"{today}T12:00:00", "Conf Room A", "Sprint review"),
                ("Lunch with Alex", f"{today}T12:30:00", f"{today}T13:30:00", "The Italian Place", ""),
                ("1:1 with Manager", f"{today}T14:00:00", f"{today}T14:30:00", "Manager's Office", ""),
                ("Gym", f"{today}T18:00:00", f"{today}T19:00:00", "Planet Fitness", ""),
            ]
            for title, start, end, loc, desc in events:
                await db.execute(
                    "INSERT INTO calendar_events (title, start_time, end_time, location, description) VALUES (?,?,?,?,?)",
                    (title, start, end, loc, desc),
                )

            await db.commit()


# ── CRUD functions ────────────────────────────────────────────────────────────

async def get_habits() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM habits ORDER BY id") as cur:
            return [dict(r) for r in await cur.fetchall()]


async def add_habit(name: str, goal: str = "") -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        now = datetime.now().isoformat(timespec="seconds")
        async with db.execute(
            "INSERT INTO habits (name, goal, streak, done_today, created_at) VALUES (?,?,0,0,?) RETURNING *",
            (name, goal, now),
        ) as cur:
            row = await cur.fetchone()
        await db.commit()
        return dict(zip([d[0] for d in cur.description], row))


async def log_habit(habit_id: int, completed: bool = True) -> dict:
    today = date.today().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        # Upsert log
        await db.execute(
            "INSERT OR REPLACE INTO habit_logs (habit_id, log_date, completed) VALUES (?,?,?)",
            (habit_id, today, int(completed)),
        )
        # Update done_today flag and streak
        if completed:
            await db.execute(
                "UPDATE habits SET done_today=1, streak=streak+1 WHERE id=?",
                (habit_id,),
            )
        else:
            await db.execute(
                "UPDATE habits SET done_today=0 WHERE id=?",
                (habit_id,),
            )
        await db.commit()
    return {"habit_id": habit_id, "completed": completed, "date": today}


async def get_tasks(done: Optional[bool] = None) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if done is None:
            async with db.execute("SELECT * FROM tasks ORDER BY priority DESC, due_date") as cur:
                return [dict(r) for r in await cur.fetchall()]
        else:
            async with db.execute(
                "SELECT * FROM tasks WHERE done=? ORDER BY priority DESC, due_date",
                (int(done),),
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]


async def add_task(title: str, due_date: str = "", priority: str = "medium") -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        now = datetime.now().isoformat(timespec="seconds")
        async with db.execute(
            "INSERT INTO tasks (title, due_date, priority, done, created_at) VALUES (?,?,?,0,?) RETURNING *",
            (title, due_date, priority, now),
        ) as cur:
            row = await cur.fetchone()
        await db.commit()
        return dict(zip([d[0] for d in cur.description], row))


async def complete_task(task_id: int) -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE tasks SET done=1 WHERE id=?", (task_id,))
        await db.commit()
    return {"task_id": task_id, "done": True}


async def get_goals() -> list[dict]:
    import json as _json
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM goals ORDER BY id") as cur:
            rows = [dict(r) for r in await cur.fetchall()]
    for row in rows:
        if isinstance(row.get("milestones"), str):
            try:
                row["milestones"] = _json.loads(row["milestones"])
            except Exception:
                row["milestones"] = []
    return rows


async def add_goal(title: str, target: float, current: float = 0.0,
                   unit: str = "", deadline: str = "", description: str = "") -> dict:
    import json as _json
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "INSERT INTO goals (title, description, target, current, unit, deadline, milestones, weekly_delta)"
            " VALUES (?,?,?,?,?,?,'[]',0) RETURNING *",
            (title, description, target, current, unit, deadline),
        ) as cur:
            row = await cur.fetchone()
        await db.commit()
        r = dict(zip([d[0] for d in cur.description], row))
        r["milestones"] = []
        return r


async def update_goal_progress(goal_id: int, current: float) -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        # Calculate weekly_delta = new - old
        async with db.execute("SELECT current FROM goals WHERE id=?", (goal_id,)) as cur:
            row = await cur.fetchone()
        old = row[0] if row else 0.0
        delta = current - old
        await db.execute(
            "UPDATE goals SET current=?, weekly_delta=? WHERE id=?",
            (current, delta, goal_id),
        )
        await db.commit()
    return {"goal_id": goal_id, "current": current, "weekly_delta": delta}


async def get_spending(month: Optional[str] = None) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if month:
            async with db.execute(
                "SELECT * FROM spending WHERE date LIKE ? ORDER BY date DESC",
                (f"{month}%",),
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]
        else:
            async with db.execute("SELECT * FROM spending ORDER BY date DESC") as cur:
                return [dict(r) for r in await cur.fetchall()]


async def add_spending(category: str, amount: float,
                       description: str = "", date_str: str = "") -> dict:
    if not date_str:
        date_str = date.today().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "INSERT INTO spending (category, amount, description, date) VALUES (?,?,?,?) RETURNING *",
            (category, amount, description, date_str),
        ) as cur:
            row = await cur.fetchone()
        await db.commit()
        return dict(zip([d[0] for d in cur.description], row))


async def get_calendar_events(event_date: Optional[str] = None) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if event_date:
            async with db.execute(
                "SELECT * FROM calendar_events WHERE start_time LIKE ? ORDER BY start_time",
                (f"{event_date}%",),
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]
        else:
            async with db.execute(
                "SELECT * FROM calendar_events ORDER BY start_time"
            ) as cur:
                return [dict(r) for r in await cur.fetchall()]


async def add_calendar_event(title: str, start_time: str, end_time: str,
                              location: str = "", description: str = "") -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "INSERT INTO calendar_events (title, start_time, end_time, location, description) VALUES (?,?,?,?,?) RETURNING *",
            (title, start_time, end_time, location, description),
        ) as cur:
            row = await cur.fetchone()
        await db.commit()
        return dict(zip([d[0] for d in cur.description], row))
