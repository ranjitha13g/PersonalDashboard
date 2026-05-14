"""Weekly Retrospective Generator — visual weekly review report."""
from __future__ import annotations
from datetime import date, timedelta
from prefab_ui.components import (
    Badge, Card, Column, Grid, Heading, Muted, Row, Separator, Text,
)
from prefab_ui.components.charts import BarChart, ChartSeries
from dashboard.models import Task, Habit, SpendingItem


def build_weekly_retro(
    tasks: list[Task],
    habits: list[Habit],
    spending: list[SpendingItem],
    analysis: str = "",
) -> None:
    """Build the Weekly Retrospective section. Call inside a PrefabApp context."""

    # Date range: last 7 days
    today = date.today()
    week_start = today - timedelta(days=6)
    Heading("📊 Weekly Retrospective", css_class="text-2xl font-bold mb-1")
    Muted(f"Week of {week_start.strftime('%b %d')} – {today.strftime('%b %d, %Y')}",
          css_class="text-sm mb-4")

    # ── Summary Stats Row ─────────────────────────────────────────────────────
    tasks_done = sum(1 for t in tasks if t.done)
    tasks_total = len(tasks)
    habits_completed = sum(1 for h in habits if h.done_today)
    habits_total = len(habits)
    total_spending = sum(s.amount for s in spending)
    completion_rate = tasks_done / tasks_total * 100 if tasks_total else 0
    habit_rate = habits_completed / habits_total * 100 if habits_total else 0

    with Grid(columns=4, gap=4, css_class="mb-6"):
        for icon, label, value, sub, variant in [
            ("✅", "Tasks Completed", f"{tasks_done}/{tasks_total}", f"{completion_rate:.0f}% rate",
             "success" if completion_rate >= 70 else "warning"),
            ("🔥", "Habits Kept", f"{habits_completed}/{habits_total}", f"{habit_rate:.0f}% rate",
             "success" if habit_rate >= 70 else "warning"),
            ("💰", "Total Spending", f"₹{total_spending:.0f}", "This week",
             "info"),
            ("📅", "Week Progress", f"{today.strftime('%A')}", f"Day {today.weekday() + 1}/7",
             "secondary"),
        ]:
            with Card(css_class="p-4 text-center"):
                Text(icon, css_class="text-2xl mb-1")
                Text(value, css_class="text-2xl font-bold")
                Text(label, css_class="text-sm font-medium")
                Badge(sub, variant=variant, css_class="text-xs mt-1")

    # ── Charts Row ────────────────────────────────────────────────────────────
    with Grid(columns=2, gap=4, css_class="mb-6"):

        # Tasks by priority chart
        with Card(css_class="p-4"):
            Heading("Tasks by Priority", css_class="text-base font-semibold mb-3")
            prio_counts = {"high": 0, "medium": 0, "low": 0}
            prio_done = {"high": 0, "medium": 0, "low": 0}
            for t in tasks:
                p = t.priority
                if p in prio_counts:
                    prio_counts[p] += 1
                    if t.done:
                        prio_done[p] += 1
            chart_data = [
                {"priority": p.capitalize(), "total": prio_counts[p], "done": prio_done[p]}
                for p in ["high", "medium", "low"]
            ]
            BarChart(
                data=chart_data,
                series=[
                    ChartSeries(data_key="total", label="Total", color="#94a3b8"),
                    ChartSeries(data_key="done", label="Done", color="#22c55e"),
                ],
                x_axis="priority",
                css_class="h-[160px]",
            )

        # Spending by category
        with Card(css_class="p-4"):
            Heading("Spending by Category", css_class="text-base font-semibold mb-3")
            cat_totals: dict[str, float] = {}
            for s in spending:
                cat_totals[s.category] = cat_totals.get(s.category, 0) + s.amount
            cat_data = [{"category": k, "amount": round(v, 2)}
                        for k, v in sorted(cat_totals.items(), key=lambda x: -x[1])]
            if cat_data:
                BarChart(
                    data=cat_data,
                    series=[ChartSeries(data_key="amount", label="USD", color="#f59e0b")],
                    x_axis="category",
                    css_class="h-[160px]",
                )
            else:
                Muted("No spending data this week.")

    # ── Habit Performance ─────────────────────────────────────────────────────
    with Card(css_class="p-4 mb-4"):
        Heading("Habit Performance", css_class="text-base font-semibold mb-3")
        with Grid(columns=3, gap=3):
            for habit in habits:
                streak_color = "success" if habit.streak >= 7 else "warning" if habit.streak >= 3 else "secondary"
                with Card(css_class="p-3 text-center"):
                    Text("✓" if habit.done_today else "—",
                         css_class=f"text-xl {'text-green-500' if habit.done_today else 'text-muted-foreground'}")
                    Text(habit.name, css_class="text-sm font-medium mt-1")
                    Badge(f"🔥 {habit.streak} day streak", variant=streak_color, css_class="text-xs mt-1")

    # ── Spending Detail ───────────────────────────────────────────────────────
    with Card(css_class="p-4 mb-4"):
        Heading("Spending Details", css_class="text-base font-semibold mb-3")
        with Column(gap=1):
            for item in sorted(spending, key=lambda x: x.amount, reverse=True)[:8]:
                with Row(gap=2, css_class="items-center justify-between py-1 border-b border-border last:border-0"):
                    with Row(gap=2, css_class="items-center"):
                        Badge(item.category, variant="outline", css_class="text-xs")
                        Text(item.description or item.category, css_class="text-sm")
                    Text(f"₹{item.amount:.2f}", css_class="text-sm font-semibold shrink-0")

    # ── LLM Weekly Analysis ───────────────────────────────────────────────────
    with Card(css_class="p-4"):
        with Row(gap=2, css_class="items-center mb-3"):
            Text("🤖", css_class="text-lg")
            Heading("AI Weekly Analysis", css_class="text-base font-semibold")
            Badge("Generated by LLM", variant="secondary", css_class="text-xs")

        if analysis:
            # Render analysis text as paragraphs
            paragraphs = [p.strip() for p in analysis.split("\n") if p.strip()]
            with Column(gap=2):
                for para in paragraphs:
                    Text(para, css_class="text-sm leading-relaxed")
        else:
            with Column(gap=2, css_class="text-center py-4"):
                Muted("Submit a prompt to generate your AI weekly analysis.")
                Muted("Use the prompt bar above and select 'Weekly Retro' section.")
