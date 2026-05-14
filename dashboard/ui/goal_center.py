"""Goal Progress Command Center — all goals with progress, milestones, deadlines."""
from __future__ import annotations
from datetime import date
from prefab_ui.components import (
    Badge, Button, Card, Column, Grid, Heading, Muted, Row, Separator, Text,
)
from dashboard.models import Goal, Milestone


def _deadline_badge_variant(days_left: int) -> str:
    if days_left < 0:
        return "secondary"
    if days_left <= 14:
        return "destructive"
    if days_left <= 30:
        return "warning"
    return "success"


def _deadline_text(days_left: int) -> str:
    if days_left < 0:
        return "No deadline"
    if days_left == 0:
        return "Due today!"
    if days_left == 1:
        return "1 day left"
    return f"{days_left} days left"


def build_goal_center(goals: list[Goal]) -> None:
    """Build the Goal Command Center section. Call inside a PrefabApp context."""

    Heading("🎯 Goal Progress Command Center", css_class="text-2xl font-bold mb-1")
    Muted("Track all your goals — progress, milestones, deadlines, and weekly momentum.")

    # ── Summary Row ──────────────────────────────────────────────────────────
    total_goals = len(goals)
    on_track = sum(1 for g in goals if g.progress_pct >= 50)
    near_deadline = sum(1 for g in goals if 0 <= g.days_left <= 30)
    total_milestones = sum(len(g.milestones) for g in goals)
    done_milestones = sum(sum(1 for m in g.milestones if m.done) for g in goals)

    with Grid(columns=4, gap=4, css_class="mt-4 mb-6"):
        for icon, label, value, variant in [
            ("🎯", "Total Goals", str(total_goals), "secondary"),
            ("✅", "On Track (≥50%)", str(on_track), "success"),
            ("⏰", "Due in 30 Days", str(near_deadline), "warning" if near_deadline else "secondary"),
            ("🏁", "Milestones Done", f"{done_milestones}/{total_milestones}", "info"),
        ]:
            with Card(css_class="p-4 text-center"):
                Text(icon, css_class="text-2xl mb-1")
                Text(value, css_class="text-2xl font-bold")
                Text(label, css_class="text-sm font-medium")
                Badge("", variant=variant, css_class="hidden")

    Separator(css_class="mb-6")

    # ── Goal Cards ────────────────────────────────────────────────────────────
    if not goals:
        with Card(css_class="p-8 text-center"):
            Text("🎯", css_class="text-4xl mb-3")
            Heading("No Goals Yet", css_class="text-lg font-semibold")
            Muted("Add your first goal using the prompt bar above!")
        return

    with Column(gap=4):
        for goal in goals:
            pct = goal.progress_pct
            days_left = goal.days_left

            # Progress bar color
            bar_color = "bg-green-500" if pct >= 70 else "bg-yellow-500" if pct >= 40 else "bg-blue-500"
            progress_variant = "success" if pct >= 70 else "warning" if pct >= 40 else "info"

            # Weekly delta badge
            delta = goal.weekly_delta
            delta_text = f"+{delta:.1f} this week" if delta > 0 else f"{delta:.1f} this week" if delta < 0 else "No change this week"
            delta_variant = "success" if delta > 0 else "destructive" if delta < 0 else "secondary"

            with Card(css_class="p-0 overflow-hidden"):
                # Top color accent bar
                with Column(css_class="p-4", gap=3):

                    # Header row: title + badges
                    with Row(gap=3, css_class="items-start justify-between flex-wrap"):
                        with Column(gap=1, css_class="flex-1"):
                            Heading(goal.title, css_class="text-lg font-bold")
                            if goal.description:
                                Muted(goal.description, css_class="text-sm")
                        with Row(gap=2, css_class="items-center flex-wrap shrink-0"):
                            Badge(delta_text, variant=delta_variant, css_class="text-xs")
                            Badge(_deadline_text(days_left),
                                  variant=_deadline_badge_variant(days_left),
                                  css_class="text-xs")

                    # Progress bar + stats
                    with Column(gap=1):
                        with Row(gap=2, css_class="items-center justify-between"):
                            Text(f"{goal.current:.1f} / {goal.target:.1f} {goal.unit}",
                                 css_class="text-sm font-medium")
                            Badge(f"{pct:.0f}%", variant=progress_variant)

                        # Visual progress bar (Tailwind width)
                        with Column(css_class="h-3 bg-muted rounded-full overflow-hidden", gap=0):
                            Text("", css_class=f"h-full {bar_color} rounded-full w-[{pct:.0f}%]")

                    Separator()

                    # Milestones
                    if goal.milestones:
                        Text("Milestones", css_class="text-sm font-semibold")
                        with Grid(columns=2, gap=2):
                            for ms in goal.milestones:
                                ms_variant = "success" if ms.done else "outline"
                                ms_icon = "✓" if ms.done else "○"
                                with Row(gap=2, css_class="items-center p-2 rounded-md bg-muted"):
                                    Text(ms_icon, css_class=f"text-sm shrink-0 {'text-green-500' if ms.done else 'text-muted-foreground'}")
                                    with Column(gap=0, css_class="flex-1 min-w-0"):
                                        Text(ms.label, css_class=f"text-xs font-medium truncate {'line-through text-muted-foreground' if ms.done else ''}")
                                        Muted(f"{ms.target:.1f} {goal.unit}", css_class="text-xs")

                    # Deadline info
                    if goal.deadline:
                        Separator()
                        with Row(gap=2, css_class="items-center justify-between"):
                            with Row(gap=1, css_class="items-center"):
                                Text("📅", css_class="text-xs")
                                Muted(f"Deadline: {goal.deadline}", css_class="text-xs")
                            if days_left >= 0 and goal.target > goal.current:
                                remaining = goal.target - goal.current
                                per_day = remaining / max(days_left, 1)
                                Muted(f"Need {per_day:.2f} {goal.unit}/day", css_class="text-xs")
