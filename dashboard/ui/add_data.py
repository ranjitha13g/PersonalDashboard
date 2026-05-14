"""Add Data section — forms to add habits, tasks, spending, goals, calendar events."""
from __future__ import annotations
from prefab_ui.components import (
    Badge, Button, Card, Column, Grid, Heading, Input, Muted, Row, Select,
    SelectOption, Separator, Text,
)
from prefab_ui.components.control_flow.conditional import If
from prefab_ui.actions import SetState, ShowToast
from prefab_ui.actions.fetch import Fetch
from prefab_ui.rx import RESULT


def build_add_data() -> None:
    """Render the Add Data section with forms for all data types."""

    with Row(gap=2, css_class="items-center mb-4"):
        Text("➕", css_class="text-2xl")
        Heading("Add Data", css_class="text-2xl font-bold")
        Badge("Persist to Database", variant="secondary")

    with Grid(columns=2, gap=4):

        # ── Add Habit ────────────────────────────────────────────────────────
        with Card(css_class="p-4"):
            with Row(gap=2, css_class="items-center mb-3"):
                Text("🔄", css_class="text-lg")
                Heading("Add Habit", css_class="text-base font-semibold")

            with Column(gap=2):
                Input(
                    name="new_habit_name",
                    placeholder="Habit name (e.g. Morning Workout)",
                    css_class="w-full",
                )
                Input(
                    name="new_habit_goal",
                    placeholder="Goal / description (optional)",
                    css_class="w-full",
                )
                Button(
                    "Add Habit ✓",
                    variant="default",
                    css_class="w-full",
                    on_click=[
                        Fetch(
                            "/api/habits?name={{ new_habit_name }}&goal={{ new_habit_goal }}",
                            method="POST",
                            on_success=[
                                SetState("habit_add_ok", True),
                                SetState("new_habit_name", ""),
                                SetState("new_habit_goal", ""),
                            ],
                            on_error=SetState("habit_add_ok", False),
                        ),
                    ],
                )
                with If("habit_add_ok"):
                    with Row(gap=1, css_class="items-center"):
                        Text("✅", css_class="text-sm")
                        Muted("Habit added successfully!", css_class="text-xs text-green-600")

        # ── Add Task ─────────────────────────────────────────────────────────
        with Card(css_class="p-4"):
            with Row(gap=2, css_class="items-center mb-3"):
                Text("✅", css_class="text-lg")
                Heading("Add Task", css_class="text-base font-semibold")

            with Column(gap=2):
                Input(
                    name="new_task_title",
                    placeholder="Task title",
                    css_class="w-full",
                )
                Input(
                    name="new_task_due",
                    input_type="date",
                    placeholder="Due date",
                    css_class="w-full",
                )
                with Select(name="new_task_priority", value="medium", css_class="w-full"):
                    SelectOption(label="🔴 High Priority",   value="high")
                    SelectOption(label="🟡 Medium Priority", value="medium")
                    SelectOption(label="🟢 Low Priority",    value="low")
                Button(
                    "Add Task ✓",
                    variant="default",
                    css_class="w-full",
                    on_click=[
                        Fetch(
                            "/api/tasks?title={{ new_task_title }}&due_date={{ new_task_due }}&priority={{ new_task_priority }}",
                            method="POST",
                            on_success=[
                                SetState("task_add_ok", True),
                                SetState("new_task_title", ""),
                                SetState("new_task_due", ""),
                            ],
                            on_error=SetState("task_add_ok", False),
                        ),
                    ],
                )
                with If("task_add_ok"):
                    with Row(gap=1, css_class="items-center"):
                        Text("✅", css_class="text-sm")
                        Muted("Task added successfully!", css_class="text-xs text-green-600")

        # ── Add Spending ─────────────────────────────────────────────────────
        with Card(css_class="p-4"):
            with Row(gap=2, css_class="items-center mb-3"):
                Text("💸", css_class="text-lg")
                Heading("Add Spending", css_class="text-base font-semibold")

            with Column(gap=2):
                with Select(name="new_spend_category", value="food", css_class="w-full"):
                    SelectOption(label="🍔 Food",          value="food")
                    SelectOption(label="🚗 Transport",     value="transport")
                    SelectOption(label="🎮 Entertainment", value="entertainment")
                    SelectOption(label="🏥 Health",        value="health")
                    SelectOption(label="🛍️ Shopping",      value="shopping")
                    SelectOption(label="📚 Education",     value="education")
                    SelectOption(label="🏠 Housing",       value="housing")
                    SelectOption(label="📦 Other",         value="other")
                Input(
                    name="new_spend_amount",
                    input_type="number",
                    placeholder="Amount (₹)",
                    min=0,
                    step=1,
                    css_class="w-full",
                )
                Input(
                    name="new_spend_desc",
                    placeholder="Description (optional)",
                    css_class="w-full",
                )
                Button(
                    "Add Spending ✓",
                    variant="default",
                    css_class="w-full",
                    on_click=[
                        Fetch(
                            "/api/spending?category={{ new_spend_category }}&amount={{ new_spend_amount }}&description={{ new_spend_desc }}",
                            method="POST",
                            on_success=[
                                SetState("spend_add_ok", True),
                                SetState("new_spend_amount", ""),
                                SetState("new_spend_desc", ""),
                            ],
                            on_error=SetState("spend_add_ok", False),
                        ),
                    ],
                )
                with If("spend_add_ok"):
                    with Row(gap=1, css_class="items-center"):
                        Text("✅", css_class="text-sm")
                        Muted("Spending entry added!", css_class="text-xs text-green-600")

        # ── Add Goal ─────────────────────────────────────────────────────────
        with Card(css_class="p-4"):
            with Row(gap=2, css_class="items-center mb-3"):
                Text("🎯", css_class="text-lg")
                Heading("Add Goal", css_class="text-base font-semibold")

            with Column(gap=2):
                Input(
                    name="new_goal_title",
                    placeholder="Goal title (e.g. Run 5km)",
                    css_class="w-full",
                )
                Input(
                    name="new_goal_target",
                    input_type="number",
                    placeholder="Target value (e.g. 5)",
                    min=0,
                    step=0.1,
                    css_class="w-full",
                )
                Input(
                    name="new_goal_unit",
                    placeholder="Unit (e.g. km, pages, ₹)",
                    css_class="w-full",
                )
                Input(
                    name="new_goal_deadline",
                    input_type="date",
                    placeholder="Deadline",
                    css_class="w-full",
                )
                Input(
                    name="new_goal_desc",
                    placeholder="Description (optional)",
                    css_class="w-full",
                )
                Button(
                    "Add Goal ✓",
                    variant="default",
                    css_class="w-full",
                    on_click=[
                        Fetch(
                            "/api/goals?title={{ new_goal_title }}&target={{ new_goal_target }}&unit={{ new_goal_unit }}&deadline={{ new_goal_deadline }}&description={{ new_goal_desc }}",
                            method="POST",
                            on_success=[
                                SetState("goal_add_ok", True),
                                SetState("new_goal_title", ""),
                                SetState("new_goal_target", ""),
                                SetState("new_goal_unit", ""),
                                SetState("new_goal_deadline", ""),
                                SetState("new_goal_desc", ""),
                            ],
                            on_error=SetState("goal_add_ok", False),
                        ),
                    ],
                )
                with If("goal_add_ok"):
                    with Row(gap=1, css_class="items-center"):
                        Text("✅", css_class="text-sm")
                        Muted("Goal added successfully!", css_class="text-xs text-green-600")

        # ── Add Calendar Event ───────────────────────────────────────────────
        with Card(css_class="p-4 col-span-2"):
            with Row(gap=2, css_class="items-center mb-3"):
                Text("📅", css_class="text-lg")
                Heading("Add Calendar Event", css_class="text-base font-semibold")

            with Grid(columns=2, gap=3):
                with Column(gap=2):
                    Input(
                        name="new_event_title",
                        placeholder="Event title",
                        css_class="w-full",
                    )
                    Input(
                        name="new_event_location",
                        placeholder="Location (optional)",
                        css_class="w-full",
                    )
                with Column(gap=2):
                    Input(
                        name="new_event_start",
                        input_type="datetime-local",
                        placeholder="Start time",
                        css_class="w-full",
                    )
                    Input(
                        name="new_event_end",
                        input_type="datetime-local",
                        placeholder="End time",
                        css_class="w-full",
                    )

            Button(
                "Add Event ✓",
                variant="default",
                css_class="w-full mt-2",
                on_click=[
                    Fetch(
                        "/api/events?title={{ new_event_title }}&start_time={{ new_event_start }}&end_time={{ new_event_end }}&location={{ new_event_location }}",
                        method="POST",
                        on_success=[
                            SetState("event_add_ok", True),
                            SetState("new_event_title", ""),
                            SetState("new_event_start", ""),
                            SetState("new_event_end", ""),
                            SetState("new_event_location", ""),
                        ],
                        on_error=SetState("event_add_ok", False),
                    ),
                ],
            )
            with If("event_add_ok"):
                with Row(gap=1, css_class="items-center mt-1"):
                    Text("✅", css_class="text-sm")
                    Muted("Calendar event added!", css_class="text-xs text-green-600")
