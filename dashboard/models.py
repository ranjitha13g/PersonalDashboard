"""All Pydantic v2 domain models for the Personal Dashboard."""
from __future__ import annotations
from datetime import datetime, date
from typing import Optional, Literal
from pydantic import BaseModel, Field


# ── Prompt Evaluation ────────────────────────────────────────────────────────

class PromptEvaluation(BaseModel):
    explicit_reasoning: bool = False
    structured_output: bool = False
    tool_separation: bool = False
    conversation_loop: bool = False
    instructional_framing: bool = False
    internal_self_checks: bool = False
    reasoning_type_awareness: bool = False
    fallbacks: bool = False
    overall_clarity: str = ""

    @property
    def score(self) -> int:
        """Count of true criteria (out of 8)."""
        fields = [
            self.explicit_reasoning, self.structured_output,
            self.tool_separation, self.conversation_loop,
            self.instructional_framing, self.internal_self_checks,
            self.reasoning_type_awareness, self.fallbacks,
        ]
        return sum(fields)


# ── Health ───────────────────────────────────────────────────────────────────

class HealthMetrics(BaseModel):
    steps: int = 0
    sleep_hours: float = 0.0
    calories: int = 0
    heart_rate: int = 0
    weight_kg: float = 0.0
    hydration_ml: int = 0
    weekly_steps: list[int] = Field(default_factory=list)  # 7 days


# ── Finance ──────────────────────────────────────────────────────────────────

class FinanceData(BaseModel):
    income: float = 0.0
    expenses: float = 0.0
    savings: float = 0.0
    budget_by_category: dict[str, float] = Field(default_factory=dict)
    actual_by_category: dict[str, float] = Field(default_factory=dict)
    monthly_spending: list[dict] = Field(default_factory=list)  # [{month, amount}]


# ── Productivity ─────────────────────────────────────────────────────────────

class ProductivityData(BaseModel):
    tasks_done: int = 0
    tasks_pending: int = 0
    meetings: int = 0
    focus_hours: float = 0.0
    daily_tasks: list[dict] = Field(default_factory=list)  # [{day, done, pending}]


# ── Social ───────────────────────────────────────────────────────────────────

class SocialData(BaseModel):
    messages_sent: int = 0
    connections: int = 0
    events_attended: int = 0
    upcoming_events: int = 0


# ── Weather ──────────────────────────────────────────────────────────────────

class ForecastDay(BaseModel):
    date: str
    max_temp_c: float
    min_temp_c: float
    condition: str
    precipitation_mm: float = 0.0


class WeatherData(BaseModel):
    city: str = "Bangalore"
    temp_c: float = 0.0
    feels_like_c: float = 0.0
    condition: str = ""
    humidity: int = 0
    wind_kph: float = 0.0
    uv_index: float = 0.0
    forecast: list[ForecastDay] = Field(default_factory=list)


# ── Calendar ─────────────────────────────────────────────────────────────────

class CalendarEvent(BaseModel):
    id: int = 0
    title: str
    start_time: str
    end_time: str
    location: str = ""
    description: str = ""


# ── News ─────────────────────────────────────────────────────────────────────

class NewsItem(BaseModel):
    headline: str
    source: str
    url: str = ""
    summary: str = ""
    published_at: str = ""


# ── Habits ───────────────────────────────────────────────────────────────────

class Habit(BaseModel):
    id: int = 0
    name: str
    goal: str = ""
    streak: int = 0
    done_today: bool = False
    created_at: str = ""


# ── Tasks ────────────────────────────────────────────────────────────────────

class Task(BaseModel):
    id: int = 0
    title: str
    due_date: str = ""
    priority: Literal["low", "medium", "high"] = "medium"
    done: bool = False
    created_at: str = ""


# ── Goals ────────────────────────────────────────────────────────────────────

class Milestone(BaseModel):
    label: str
    target: float
    done: bool = False


class Goal(BaseModel):
    id: int = 0
    title: str
    description: str = ""
    target: float
    current: float = 0.0
    unit: str = ""
    deadline: str = ""
    milestones: list[Milestone] = Field(default_factory=list)
    weekly_delta: float = 0.0

    @property
    def progress_pct(self) -> float:
        if self.target == 0:
            return 0.0
        return min(100.0, round(self.current / self.target * 100, 1))

    @property
    def days_left(self) -> int:
        if not self.deadline:
            return -1
        try:
            dl = datetime.strptime(self.deadline, "%Y-%m-%d").date()
            return max(0, (dl - date.today()).days)
        except ValueError:
            return -1


# ── Spending ─────────────────────────────────────────────────────────────────

class SpendingItem(BaseModel):
    id: int = 0
    category: str
    amount: float
    description: str = ""
    date: str = ""


# ── API request / response shapes ────────────────────────────────────────────

class PromptRequest(BaseModel):
    prompt: str
    section: Literal["life", "morning", "weekly", "goals", "general"] = "general"
    provider: str = "auto"   # e.g. "gemini", "groq", "cerebras", "nvidia", "openrouter", "github"


class PromptResponse(BaseModel):
    evaluation: PromptEvaluation
    ui: dict                    # PrefabApp.to_json()
    message: str = ""
