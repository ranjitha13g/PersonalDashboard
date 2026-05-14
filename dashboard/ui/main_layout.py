"""Main layout builder — navigation tabs, prompt bar, evaluation card, section content."""
from __future__ import annotations
from prefab_ui.app import PrefabApp
from prefab_ui.components import (
    Badge, Button, Card, Column, Grid, Heading, Input, Loader, Muted,
    Row, Select, SelectOption, Separator, Text, Textarea,
)
from prefab_ui.components.tabs import Tabs, Tab
from prefab_ui.components.markdown import Markdown
from prefab_ui.components.control_flow.conditional import If
from prefab_ui.actions import SetState
from prefab_ui.actions.fetch import Fetch
from prefab_ui.rx import RESULT
from dashboard.models import (
    PromptEvaluation,
    HealthMetrics, FinanceData, ProductivityData, SocialData,
    WeatherData, CalendarEvent, NewsItem, Habit, Task, Goal, SpendingItem,
)
from dashboard.ui import life_dashboard, morning_briefing, weekly_retro, goal_center, add_data

# ── Tab definitions ───────────────────────────────────────────────────────────
_TABS = [
    ("life",    "🌐 Life Dashboard"),
    ("morning", "🌅 Morning Briefing"),
    ("weekly",  "📊 Weekly Retro"),
    ("goals",   "🎯 Goal Center"),
]


def build_eval_card(evaluation: PromptEvaluation) -> None:
    """Render the static prompt evaluation result card (server-rendered path)."""
    score = evaluation.score
    score_variant = "success" if score >= 6 else "warning" if score >= 3 else "destructive"

    with Card(css_class="p-4 border-l-4 border-l-blue-400 mb-4"):
        with Row(gap=2, css_class="items-center justify-between mb-2"):
            with Row(gap=2, css_class="items-center"):
                Text("🔍", css_class="text-base")
                Heading("Prompt Evaluation", css_class="text-sm font-semibold")
            Badge(f"{score}/8 criteria met", variant=score_variant)

        with Grid(columns=4, gap=2, css_class="mb-2"):
            criteria = [
                ("explicit_reasoning",     "Explicit Reasoning"),
                ("structured_output",      "Structured Output"),
                ("tool_separation",        "Tool Separation"),
                ("conversation_loop",      "Conversation Loop"),
                ("instructional_framing",  "Instructional Framing"),
                ("internal_self_checks",   "Self-Checks"),
                ("reasoning_type_awareness", "Reasoning Awareness"),
                ("fallbacks",              "Fallbacks"),
            ]
            for field, label in criteria:
                val = getattr(evaluation, field, False)
                Badge(
                    ("✓ " if val else "✗ ") + label,
                    variant="success" if val else "secondary",
                    css_class="text-xs",
                )

        if evaluation.overall_clarity:
            Separator(css_class="my-1")
            Muted(f"💬 {evaluation.overall_clarity}", css_class="text-xs italic")


_PROVIDERS = [
    ("auto",        "🤖 Auto (Gateway Default)"),
    ("gemini",      "✨ Gemini"),
    ("groq",        "⚡ Groq"),
    ("cerebras",    "🧠 Cerebras"),
    ("nvidia",      "🟢 NVIDIA"),
    ("openrouter",  "🔀 OpenRouter"),
    ("github",      "🐙 GitHub Models"),
]


def build_prompt_bar(active_section: str = "general") -> None:
    """Render the prompt input form with provider selector and live result display."""
    with Card(css_class="p-4 mb-4"):
        with Row(gap=2, css_class="items-center mb-3"):
            Text("💬", css_class="text-lg")
            Heading("Ask Anything", css_class="text-base font-semibold")
            Badge("LLM Gateway V2", variant="secondary", css_class="text-xs")

        Textarea(
            name="user_prompt",
            placeholder="Ask anything — dashboard data, general knowledge, coding help, math, advice… e.g. 'Summarize my habits' or 'What is the capital of France?' or 'Write a Python function to sort a list'",
            css_class="min-h-[80px] resize-none w-full mb-2",
        )

        with Row(gap=2, css_class="items-center flex-wrap"):
            # Section selector — context manager so options nest inside Select
            with Select(name="prompt_section", value=active_section, css_class="w-44"):
                SelectOption(label="General",          value="general")
                SelectOption(label="Life Dashboard",   value="life")
                SelectOption(label="Morning Briefing", value="morning")
                SelectOption(label="Weekly Retro",     value="weekly")
                SelectOption(label="Goal Center",      value="goals")
            # Provider selector — context manager
            with Select(name="llm_provider", value="auto", css_class="w-52"):
                for val, lbl in _PROVIDERS:
                    SelectOption(label=lbl, value=val)
            Button(
                "Analyze & Run ✨",
                variant="default",
                on_click=[
                    SetState("prompt_loading", True),
                    SetState("prompt_md", ""),
                    SetState("prompt_score", 0),
                    Fetch(
                        "/api/prompt",
                        method="POST",
                        body={
                            "prompt":   "{{ user_prompt }}",
                            "section":  "{{ prompt_section }}",
                            "provider": "{{ llm_provider }}",
                        },
                        on_success=[
                            SetState("prompt_loading", False),
                            SetState("prompt_md",     RESULT.markdown),
                            SetState("prompt_score",  RESULT.score),
                            SetState("prompt_answer", RESULT.answer),
                        ],
                        on_error=[
                            SetState("prompt_loading", False),
                            SetState("prompt_md", "❌ Request failed — check the server logs."),
                            SetState("prompt_answer", ""),
                        ],
                    ),
                ],
            )

        Muted(
            "Ask anything — dashboard questions use your real data; all other queries go straight to the LLM.",
            css_class="text-xs mt-2",
        )

    # ── Loading spinner ───────────────────────────────────────────────────────
    with If("prompt_loading"):
        with Card(css_class="p-4 mb-4 border-l-4 border-l-blue-400"):
            with Row(gap=3, css_class="items-center"):
                Loader(variant="dots")
                Text("Evaluating your prompt…", css_class="text-sm text-muted-foreground")

    # ── Result card (shown after response arrives) ────────────────────────────
    with If("prompt_md"):
        with Card(css_class="p-4 mb-4 border-l-4 border-l-amber-400"):
            with Row(gap=2, css_class="items-center justify-between mb-3"):
                with Row(gap=2, css_class="items-center"):
                    Text("🔍", css_class="text-base")
                    Heading("Prompt Evaluation", css_class="text-sm font-semibold")
                with Row(gap=2):
                    Badge("{{ prompt_score }}/8", variant="secondary")
                    Button(
                        "✕ Clear",
                        variant="ghost",
                        css_class="text-xs h-6 px-2",
                        on_click=[
                            SetState("prompt_md", ""),
                            SetState("prompt_score", 0),
                            SetState("prompt_answer", ""),
                        ],
                    )
            Separator(css_class="mb-3")
            Markdown("{{ prompt_md }}")

    # ── LLM answer card (shown when an answer is available) ──────────────────
    with If("prompt_answer"):
        with Card(css_class="p-4 mb-4 border-l-4 border-l-blue-500"):
            with Row(gap=2, css_class="items-center mb-3"):
                Text("🤖", css_class="text-base")
                Heading("Dashboard Answer", css_class="text-sm font-semibold")
                Badge("Based on your data", variant="secondary", css_class="text-xs")
            Separator(css_class="mb-3")
            Markdown("{{ prompt_answer }}")


# build_tab_bar is no longer needed — replaced by native Tabs in build_full_dashboard


def build_full_dashboard(
    active_tab: str,
    health: HealthMetrics,
    finance: FinanceData,
    productivity: ProductivityData,
    social: SocialData,
    weather: WeatherData,
    events: list[CalendarEvent],
    news: list[NewsItem],
    tasks: list[Task],
    habits: list[Habit],
    goals: list[Goal],
    spending: list[SpendingItem],
    evaluation: PromptEvaluation | None = None,   # kept for backward-compat, unused
    weekly_analysis: str = "",
) -> PrefabApp:
    """Build the complete dashboard PrefabApp."""

    with PrefabApp(
        title="All-in-One Personal Dashboard",
        css_class="max-w-7xl mx-auto p-4",
        state={
            "active_tab": active_tab,
            "user_prompt": "",
            "prompt_section": "general",
            "llm_provider": "auto",
            "prompt_loading": False,
            "prompt_md": "",
            "prompt_score": 0,
            "prompt_answer": "",
            # Add Data form state
            "new_habit_name": "", "new_habit_goal": "", "habit_add_ok": False,
            "new_task_title": "", "new_task_due": "", "new_task_priority": "medium", "task_add_ok": False,
            "new_spend_category": "food", "new_spend_amount": "", "new_spend_desc": "", "spend_add_ok": False,
            "new_goal_title": "", "new_goal_target": "", "new_goal_unit": "", "new_goal_deadline": "", "new_goal_desc": "", "goal_add_ok": False,
            "new_event_title": "", "new_event_start": "", "new_event_end": "", "new_event_location": "", "event_add_ok": False,
        },
    ) as app:
        # App title bar
        with Row(gap=3, css_class="items-center justify-between mb-4"):
            with Row(gap=2, css_class="items-center"):
                Text("🏠", css_class="text-2xl")
                Heading("Personal Dashboard", css_class="text-2xl font-bold")
            Badge("All-in-One", variant="secondary")

        Separator(css_class="mb-4")

        # Prompt bar with inline loading/result display
        build_prompt_bar(active_tab)

        # Tab navigation + section content
        _tab_titles = {
            "life": "🌐 Life Dashboard",
            "morning": "🌅 Morning Briefing",
            "weekly": "📊 Weekly Retro",
            "goals": "🎯 Goal Center",
            "add": "➕ Add Data",
        }
        with Tabs(value=_tab_titles.get(active_tab, "🌐 Life Dashboard"), variant="line"):
            with Tab(title="🌐 Life Dashboard"):
                life_dashboard.build_life_dashboard(health, finance, productivity, social)
            with Tab(title="🌅 Morning Briefing"):
                morning_briefing.build_morning_briefing(weather, events, news, tasks, habits)
            with Tab(title="📊 Weekly Retro"):
                weekly_retro.build_weekly_retro(
                    tasks=[Task(**t) if isinstance(t, dict) else t for t in tasks],
                    habits=[Habit(**h) if isinstance(h, dict) else h for h in habits],
                    spending=[SpendingItem(**s) if isinstance(s, dict) else s for s in spending],
                    analysis=weekly_analysis,
                )
            with Tab(title="🎯 Goal Center"):
                goal_center.build_goal_center(goals)
            with Tab(title="➕ Add Data"):
                add_data.build_add_data()

    return app
