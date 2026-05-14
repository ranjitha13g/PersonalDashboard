"""LLM Gateway V2 wrapper for the Personal Dashboard.

Reads prompt_instructure.md, evaluates prompts, and generates data/insights.
"""
from __future__ import annotations
import sys
import os
from pathlib import Path

# Allow importing llm_gatewayV2 from parent directory
_PARENT = Path(__file__).parent.parent
if str(_PARENT) not in sys.path:
    sys.path.insert(0, str(_PARENT))

from dotenv import load_dotenv
load_dotenv(_PARENT / ".env")

from llm_gatewayV2.client import LLM
from dashboard.models import (
    PromptEvaluation, HealthMetrics, FinanceData,
    ProductivityData, SocialData,
)

_RUBRIC_PATH = Path(__file__).parent / "promp_instructure.md"
_llm = LLM()  # connects to http://localhost:8100

_PROVIDER_SHORTCUTS = {
    "auto": None,
    "gemini": "gemini",
    "groq": "groq",
    "cerebras": "cerebras",
    "nvidia": "nvidia",
    "openrouter": "openrouter",
    "github": "github",
    "ollama": "ollama",
}

def _provider_arg(provider: str | None) -> dict:
    """Return kwargs to pass to LLM.chat() for the selected provider."""
    if not provider or provider == "auto":
        return {}
    canonical = _PROVIDER_SHORTCUTS.get(provider.lower(), provider.lower())
    return {"provider": canonical} if canonical else {}


def _rubric() -> str:
    """Read the prompt evaluation rubric from promp_instructure.md."""
    try:
        return _RUBRIC_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def evaluate_prompt(prompt: str, provider: str = "auto") -> PromptEvaluation:
    """Evaluate a user prompt using the rubric from promp_instructure.md.

    Returns a PromptEvaluation with boolean flags and overall_clarity text.
    Always succeeds — falls back to a neutral evaluation on error.
    """
    rubric = _rubric()
    system = f"""You are a Prompt Evaluation Assistant.

{rubric}

You MUST respond with ONLY a valid JSON object matching exactly this schema:
{{
  "explicit_reasoning": <bool>,
  "structured_output": <bool>,
  "tool_separation": <bool>,
  "conversation_loop": <bool>,
  "instructional_framing": <bool>,
  "internal_self_checks": <bool>,
  "reasoning_type_awareness": <bool>,
  "fallbacks": <bool>,
  "overall_clarity": "<string>"
}}
No extra text, no markdown fences. Just the JSON."""

    # Use a minimal inline schema to avoid Pydantic meta-schema artifacts
    schema = {
        "type": "object",
        "properties": {
            "explicit_reasoning": {"type": "boolean"},
            "structured_output": {"type": "boolean"},
            "tool_separation": {"type": "boolean"},
            "conversation_loop": {"type": "boolean"},
            "instructional_framing": {"type": "boolean"},
            "internal_self_checks": {"type": "boolean"},
            "reasoning_type_awareness": {"type": "boolean"},
            "fallbacks": {"type": "boolean"},
            "overall_clarity": {"type": "string"},
        },
        "required": [
            "explicit_reasoning", "structured_output", "tool_separation",
            "conversation_loop", "instructional_framing", "internal_self_checks",
            "reasoning_type_awareness", "fallbacks", "overall_clarity",
        ],
        "additionalProperties": False,
    }

    try:
        reply = _llm.chat(
            prompt=f"Evaluate this prompt:\n\n{prompt}",
            system=system,
            response_format={"type": "json_schema", "schema": schema, "name": "PromptEvaluation", "strict": True},
            temperature=0,
            max_tokens=512,
            reasoning="off",
            **_provider_arg(provider),
        )
        parsed = reply.get("parsed") or {}
        if parsed:
            return PromptEvaluation(**parsed)
        # Fallback: parse from text
        import json
        text = reply.get("text", "{}").strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return PromptEvaluation(**json.loads(text))
    except Exception as exc:
        return PromptEvaluation(
            overall_clarity=f"Evaluation unavailable: {exc}"
        )


def generate_health_data() -> HealthMetrics:
    """Ask the LLM to simulate realistic daily health metrics."""
    from datetime import date
    schema = HealthMetrics.model_json_schema()
    schema.pop("$schema", None)
    schema.pop("title", None)
    try:
        reply = _llm.chat(
            prompt=(
                f"Today is {date.today().isoformat()}. "
                "Generate realistic daily health metrics for a moderately active adult. "
                "weekly_steps should be a list of 7 integers representing steps for the last 7 days."
            ),
            response_format={"type": "json_schema", "schema": schema, "name": "HealthMetrics", "strict": True},
            temperature=0.7,
            max_tokens=512,
        )
        parsed = reply.get("parsed") or {}
        if parsed:
            return HealthMetrics(**parsed)
        import json
        return HealthMetrics(**json.loads(reply.get("text", "{}")))
    except Exception:
        return HealthMetrics(
            steps=8432, sleep_hours=7.2, calories=2100, heart_rate=72,
            weight_kg=75.0, hydration_ml=1800,
            weekly_steps=[7200, 9100, 8400, 6500, 10200, 7800, 8432],
        )


def generate_finance_data() -> FinanceData:
    """Ask the LLM to simulate realistic monthly finance data."""
    schema = FinanceData.model_json_schema()
    schema.pop("$schema", None)
    schema.pop("title", None)
    try:
        reply = _llm.chat(
            prompt=(
                "Generate realistic monthly personal finance data for a young professional. "
                "budget_by_category and actual_by_category should have the same keys: "
                "Food, Rent, Transport, Entertainment, Health, Shopping, Utilities. "
                "monthly_spending should be a list of 6 dicts with keys 'month' (e.g. 'Jan') and 'amount'."
            ),
            response_format={"type": "json_schema", "schema": schema, "name": "FinanceData", "strict": True},
            temperature=0.7,
            max_tokens=600,
        )
        parsed = reply.get("parsed") or {}
        if parsed:
            return FinanceData(**parsed)
        import json
        return FinanceData(**json.loads(reply.get("text", "{}")))
    except Exception:
        return FinanceData(
            income=5000.0, expenses=3200.0, savings=1800.0,
            budget_by_category={"Food": 600, "Rent": 1500, "Transport": 150, "Entertainment": 100, "Health": 100, "Shopping": 200, "Utilities": 200},
            actual_by_category={"Food": 650, "Rent": 1500, "Transport": 120, "Entertainment": 180, "Health": 90, "Shopping": 320, "Utilities": 190},
            monthly_spending=[
                {"month": "Dec", "amount": 3100}, {"month": "Jan", "amount": 3300},
                {"month": "Feb", "amount": 2900}, {"month": "Mar", "amount": 3400},
                {"month": "Apr", "amount": 3150}, {"month": "May", "amount": 3200},
            ],
        )


def generate_productivity_data() -> ProductivityData:
    """Simulate productivity data."""
    schema = ProductivityData.model_json_schema()
    schema.pop("$schema", None)
    schema.pop("title", None)
    try:
        reply = _llm.chat(
            prompt=(
                "Generate realistic productivity stats for a software engineer's workday. "
                "daily_tasks should be a list of 7 dicts with keys 'day' (Mon-Sun), 'done' (int), 'pending' (int)."
            ),
            response_format={"type": "json_schema", "schema": schema, "name": "ProductivityData", "strict": True},
            temperature=0.7,
            max_tokens=400,
        )
        parsed = reply.get("parsed") or {}
        if parsed:
            return ProductivityData(**parsed)
        import json
        return ProductivityData(**json.loads(reply.get("text", "{}")))
    except Exception:
        return ProductivityData(
            tasks_done=6, tasks_pending=4, meetings=3, focus_hours=4.5,
            daily_tasks=[
                {"day": "Mon", "done": 5, "pending": 2},
                {"day": "Tue", "done": 7, "pending": 1},
                {"day": "Wed", "done": 4, "pending": 3},
                {"day": "Thu", "done": 6, "pending": 2},
                {"day": "Fri", "done": 8, "pending": 0},
                {"day": "Sat", "done": 2, "pending": 1},
                {"day": "Sun", "done": 1, "pending": 0},
            ],
        )


def generate_weekly_analysis(week_data: dict, provider: str = "auto") -> str:
    """Generate a narrative weekly review using the LLM."""
    try:
        prompt = (
            "You are a personal coach writing a weekly retrospective. "
            "Based on the following data, write a concise weekly review with sections: "
            "🏆 Wins, 🎯 Focus Areas, 💡 Insights. Keep it under 200 words.\n\n"
            f"Data: {week_data}"
        )
        reply = _llm.chat(prompt=prompt, temperature=0.7, max_tokens=300,
                          **_provider_arg(provider))
        return reply.get("text", "")
    except Exception as exc:
        return f"Weekly analysis unavailable: {exc}"


def answer_dashboard_query(prompt: str, context: dict, provider: str = "auto") -> str:
    """Answer any user query — general or dashboard-specific.

    Dashboard data is provided as background context. The LLM decides
    whether to use it. General knowledge questions are answered freely.
    """
    try:
        # Build a compact dashboard context summary
        ctx_lines = []
        if "habits" in context and context["habits"]:
            ctx_lines.append("### Habits")
            for h in context["habits"]:
                status = "✅" if getattr(h, "done_today", False) else "❌"
                streak = getattr(h, "streak", 0)
                ctx_lines.append(f"- {h.name}: {status} today, streak={streak} days")
        if "tasks" in context and context["tasks"]:
            ctx_lines.append("### Tasks")
            for t in context["tasks"]:
                done = "✅" if getattr(t, "done", False) else "⏳"
                ctx_lines.append(f"- [{done}] {t.title} (priority={getattr(t, 'priority', 'medium')}, due={getattr(t, 'due_date', 'N/A')})")
        if "goals" in context and context["goals"]:
            ctx_lines.append("### Goals")
            for g in context["goals"]:
                pct = getattr(g, "progress_pct", 0)
                ctx_lines.append(f"- {g.title}: {pct:.0f}% complete, deadline={getattr(g, 'deadline', 'N/A')}")
        if "spending" in context and context["spending"]:
            total = sum(getattr(s, "amount", 0) for s in context["spending"])
            by_cat: dict = {}
            for s in context["spending"]:
                cat = getattr(s, "category", "Other")
                by_cat[cat] = by_cat.get(cat, 0) + getattr(s, "amount", 0)
            ctx_lines.append("### Spending")
            ctx_lines.append(f"- Total: ${total:.2f}")
            for cat, amt in sorted(by_cat.items(), key=lambda x: -x[1])[:5]:
                ctx_lines.append(f"  - {cat}: ${amt:.2f}")
        if "health" in context:
            h = context["health"]
            if hasattr(h, "steps"):
                ctx_lines.append(
                    f"### Health\n- Steps: {h.steps:,}, Sleep: {h.sleep_hours}h, "
                    f"Heart rate: {h.heart_rate} bpm, Calories: {h.calories} kcal"
                )
        if "finance" in context:
            f = context["finance"]
            if hasattr(f, "income"):
                ctx_lines.append(
                    f"### Finance\n- Income: \u20b9{f.income:,.0f}, "
                    f"Expenses: \u20b9{f.expenses:,.0f}, Savings: \u20b9{f.savings:,.0f}"
                )

        context_block = "\n".join(ctx_lines)

        system = (
            "You are a smart, helpful assistant. "
            "You can answer ANY question — general knowledge, coding, math, science, advice, creative writing, or anything else. "
            "You also have access to the user's personal dashboard data (habits, tasks, goals, spending, health, finance) shown below. "
            "Use the dashboard data ONLY if the question is related to it; otherwise answer the question directly from your own knowledge. "
            "Format your response in clean Markdown. Be concise but complete."
        )

        user_msg = f"""<dashboard_context>
{context_block if context_block else 'No dashboard data available.'}
</dashboard_context>

User question: {prompt}"""

        reply = _llm.chat(
            prompt=user_msg,
            system=system,
            temperature=0.5,
            max_tokens=800,
            **_provider_arg(provider),
        )
        return reply.get("text", "")
    except Exception as exc:
        return f"Could not answer query: {exc}"
