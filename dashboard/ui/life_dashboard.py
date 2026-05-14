"""Life Dashboard — Health, Finance, Productivity, Social stats in one view."""
from __future__ import annotations
from prefab_ui.app import PrefabApp
from prefab_ui.components import (
    Badge, Button, Card, Column, Grid, Heading, Muted, Row, Text,
)
from prefab_ui.components.charts import BarChart, ChartSeries, LineChart
from dashboard.models import (
    HealthMetrics, FinanceData, ProductivityData, SocialData,
)


def _progress_bar_html(value: float, color: str = "#3b82f6") -> str:
    """Simple inline progress bar using Tailwind width trick via CSS."""
    pct = max(0, min(100, value))
    return f"{pct:.0f}%"


def build_life_dashboard(
    health: HealthMetrics,
    finance: FinanceData,
    productivity: ProductivityData,
    social: SocialData,
) -> None:
    """Build the Life Dashboard section. Call inside a PrefabApp context."""

    Heading("🌐 Life Dashboard", css_class="text-2xl font-bold mb-4")
    Muted("Your personal mission control — health, finance, productivity, and social at a glance.")

    with Grid(columns=2, gap=6, css_class="mt-6"):

        # ── Health Card ──────────────────────────────────────────────────────
        with Card(css_class="p-0"):
            from prefab_ui.components import Separator
            with Column(css_class="p-4", gap=3):
                with Row(gap=2, css_class="items-center"):
                    Text("❤️", css_class="text-xl")
                    Heading("Health", css_class="text-lg font-semibold")
                    Badge("Today", variant="secondary")

                # Key metrics row
                with Grid(columns=4, gap=2):
                    for label, value, unit in [
                        ("Steps", f"{health.steps:,}", "steps"),
                        ("Sleep", f"{health.sleep_hours:.1f}", "hrs"),
                        ("Calories", f"{health.calories:,}", "kcal"),
                        ("HR", f"{health.heart_rate}", "bpm"),
                    ]:
                        with Column(css_class="text-center p-2 bg-muted rounded-lg", gap=0):
                            Text(value, css_class="text-xl font-bold")
                            Muted(label, css_class="text-xs")

                Separator()

                # Weekly steps bar chart
                Text("Weekly Steps", css_class="text-sm font-medium")
                days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
                chart_data = [
                    {"day": days[i % 7], "steps": v}
                    for i, v in enumerate(health.weekly_steps or [0] * 7)
                ]
                BarChart(
                    data=chart_data,
                    series=[ChartSeries(data_key="steps", label="Steps", color="#3b82f6")],
                    x_axis="day",
                    css_class="h-[120px]",
                )

                # Hydration row
                with Row(gap=2, css_class="items-center justify-between"):
                    Text("💧 Hydration", css_class="text-sm")
                    Badge(f"{health.hydration_ml} ml", variant="info")

        # ── Finance Card ─────────────────────────────────────────────────────
        with Card(css_class="p-0"):
            from prefab_ui.components import Separator
            with Column(css_class="p-4", gap=3):
                with Row(gap=2, css_class="items-center"):
                    Text("💰", css_class="text-xl")
                    Heading("Finance", css_class="text-lg font-semibold")
                    Badge("This Month", variant="secondary")

                # Income / Expenses / Savings
                with Grid(columns=3, gap=2):
                    for label, value, variant in [
                        ("Income", f"\u20b9{finance.income:,.0f}", "success"),
                        ("Expenses", f"\u20b9{finance.expenses:,.0f}", "destructive"),
                        ("Savings", f"\u20b9{finance.savings:,.0f}", "info"),
                    ]:
                        with Column(css_class="text-center p-2 bg-muted rounded-lg", gap=0):
                            Text(value, css_class="text-lg font-bold")
                            Muted(label, css_class="text-xs")

                Separator()

                # Monthly spending line chart
                Text("6-Month Spending", css_class="text-sm font-medium")
                LineChart(
                    data=finance.monthly_spending or [],
                    series=[ChartSeries(data_key="amount", label="Spending", color="#ef4444")],
                    x_axis="month",
                    css_class="h-[100px]",
                )

                Separator()

                # Budget vs Actual progress
                Text("Budget vs Actual", css_class="text-sm font-medium")
                cats = list(finance.budget_by_category.keys())[:4]
                for cat in cats:
                    budget = finance.budget_by_category.get(cat, 0)
                    actual = finance.actual_by_category.get(cat, 0)
                    pct = min(100, actual / budget * 100) if budget else 0
                    over = actual > budget
                    with Row(gap=2, css_class="items-center justify-between"):
                        Text(cat, css_class="text-xs w-20 shrink-0")
                        with Column(css_class="flex-1", gap=0):
                            with Row(css_class="h-2 bg-muted rounded-full overflow-hidden", gap=0):
                                Text("", css_class=f"h-full rounded-full {'bg-red-400' if over else 'bg-green-400'} w-[{pct:.0f}%]")
                        Badge(f"\u20b9{actual:.0f}", variant="destructive" if over else "success",
                              css_class="text-xs shrink-0")

        # ── Productivity Card ─────────────────────────────────────────────────
        with Card(css_class="p-0"):
            from prefab_ui.components import Separator
            with Column(css_class="p-4", gap=3):
                with Row(gap=2, css_class="items-center"):
                    Text("⚡", css_class="text-xl")
                    Heading("Productivity", css_class="text-lg font-semibold")
                    Badge("Today", variant="secondary")

                # Stats row
                with Grid(columns=4, gap=2):
                    for label, value in [
                        ("Done", str(productivity.tasks_done)),
                        ("Pending", str(productivity.tasks_pending)),
                        ("Meetings", str(productivity.meetings)),
                        ("Focus hrs", f"{productivity.focus_hours:.1f}"),
                    ]:
                        with Column(css_class="text-center p-2 bg-muted rounded-lg", gap=0):
                            Text(value, css_class="text-xl font-bold")
                            Muted(label, css_class="text-xs")

                Separator()

                # Daily tasks chart
                Text("Tasks This Week", css_class="text-sm font-medium")
                BarChart(
                    data=productivity.daily_tasks or [],
                    series=[
                        ChartSeries(data_key="done", label="Done", color="#22c55e"),
                        ChartSeries(data_key="pending", label="Pending", color="#f59e0b"),
                    ],
                    x_axis="day",
                    css_class="h-[120px]",
                )

                # Completion rate
                total = productivity.tasks_done + productivity.tasks_pending
                rate = productivity.tasks_done / total * 100 if total else 0
                with Row(gap=2, css_class="items-center justify-between mt-1"):
                    Text("Completion rate", css_class="text-sm")
                    Badge(f"{rate:.0f}%",
                          variant="success" if rate >= 70 else "warning" if rate >= 40 else "destructive")

        # ── Social Card ──────────────────────────────────────────────────────
        with Card(css_class="p-0"):
            from prefab_ui.components import Separator
            with Column(css_class="p-4", gap=3):
                with Row(gap=2, css_class="items-center"):
                    Text("🤝", css_class="text-xl")
                    Heading("Social", css_class="text-lg font-semibold")
                    Badge("This Week", variant="secondary")

                # Stats
                with Grid(columns=2, gap=3, css_class="mt-1"):
                    for label, value, icon in [
                        ("Messages Sent", str(social.messages_sent), "💬"),
                        ("Connections", str(social.connections), "👥"),
                        ("Events Attended", str(social.events_attended), "🎉"),
                        ("Upcoming Events", str(social.upcoming_events), "📅"),
                    ]:
                        with Card(css_class="p-3"):
                            with Row(gap=2, css_class="items-center"):
                                Text(icon, css_class="text-2xl")
                                with Column(gap=0):
                                    Text(value, css_class="text-2xl font-bold")
                                    Muted(label, css_class="text-xs")

                Separator()

                # Activity tips
                Text("💡 Tip of the day", css_class="text-sm font-medium")
                Muted(
                    "Reach out to one person you haven't connected with recently.",
                    css_class="text-xs italic",
                )
