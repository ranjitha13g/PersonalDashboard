"""Morning Briefing Dashboard — weather, calendar, news, tasks, habits."""
from __future__ import annotations
from datetime import date
from prefab_ui.components import (
    Badge, Card, Column, Grid, Heading, Link, Muted, Row, Separator, Text,
)
from prefab_ui.components.control_flow import ForEach
from dashboard.models import WeatherData, CalendarEvent, NewsItem, Habit, Task

# Weather condition → emoji
_WEATHER_EMOJI = {
    "Clear Sky": "☀️", "Mainly Clear": "🌤️", "Partly Cloudy": "⛅",
    "Overcast": "☁️", "Foggy": "🌫️",
    "Drizzle": "🌦️", "Rain": "🌧️", "Snow": "❄️",
    "Thunderstorm": "⛈️", "Showers": "🌦️",
}

def _weather_emoji(condition: str) -> str:
    for key, emoji in _WEATHER_EMOJI.items():
        if key.lower() in condition.lower():
            return emoji
    return "🌡️"


def build_morning_briefing(
    weather: WeatherData,
    events: list[CalendarEvent],
    news: list[NewsItem],
    tasks: list[Task],
    habits: list[Habit],
) -> None:
    """Build the Morning Briefing section. Call inside a PrefabApp context."""

    today_str = date.today().strftime("%A, %B %d, %Y")
    Heading("🌅 Morning Briefing", css_class="text-2xl font-bold mb-1")
    Muted(today_str, css_class="text-sm mb-4")

    # ── Weather Banner ────────────────────────────────────────────────────────
    with Card(css_class="p-4 mb-4 bg-gradient-to-r from-blue-50 to-sky-50 dark:from-blue-950 dark:to-sky-950"):
        with Row(gap=4, css_class="items-center justify-between"):
            # Left: current weather
            with Row(gap=3, css_class="items-center"):
                emoji = _weather_emoji(weather.condition)
                Text(emoji, css_class="text-5xl")
                with Column(gap=0):
                    Text(f"{weather.temp_c:.0f}°C", css_class="text-3xl font-bold")
                    Text(weather.condition, css_class="text-sm font-medium text-muted-foreground")
                    Text(weather.city, css_class="text-xs text-muted-foreground")

            # Right: extra info + forecast
            with Column(gap=2):
                with Row(gap=3):
                    with Column(gap=0, css_class="text-center"):
                        Muted("Feels like")
                        Text(f"{weather.feels_like_c:.0f}°C", css_class="font-semibold")
                    with Column(gap=0, css_class="text-center"):
                        Muted("Humidity")
                        Text(f"{weather.humidity}%", css_class="font-semibold")
                    with Column(gap=0, css_class="text-center"):
                        Muted("Wind")
                        Text(f"{weather.wind_kph:.0f} km/h", css_class="font-semibold")
                    with Column(gap=0, css_class="text-center"):
                        Muted("UV Index")
                        uv = weather.uv_index
                        uv_variant = "success" if uv < 3 else "warning" if uv < 6 else "destructive"
                        Badge(f"{uv:.0f}", variant=uv_variant)

        # 5-day forecast strip
        Separator(css_class="my-2")
        with Row(gap=2, css_class="justify-between mt-1 overflow-x-auto"):
            for day in weather.forecast[:5]:
                day_name = date.fromisoformat(day.date).strftime("%a") if day.date else "—"
                emoji = _weather_emoji(day.condition)
                with Column(css_class="text-center min-w-[60px]", gap=0):
                    Muted(day_name, css_class="text-xs")
                    Text(emoji, css_class="text-lg")
                    Text(f"{day.max_temp_c:.0f}°", css_class="text-sm font-semibold")
                    Muted(f"{day.min_temp_c:.0f}°", css_class="text-xs")

    # ── Main 2-column layout ──────────────────────────────────────────────────
    with Grid(columns=[3, 2], gap=4):

        # Left column: Calendar + News
        with Column(gap=4):

            # Calendar Events
            with Card(css_class="p-4"):
                with Row(gap=2, css_class="items-center mb-3"):
                    Text("📅", css_class="text-lg")
                    Heading("Today's Schedule", css_class="text-base font-semibold")
                    Badge(str(len(events)), variant="secondary")

                if events:
                    with Column(gap=2):
                        for event in events:
                            start = event.start_time.split("T")[-1][:5] if "T" in event.start_time else event.start_time
                            end = event.end_time.split("T")[-1][:5] if "T" in event.end_time else event.end_time
                            with Card(css_class="p-3 border-l-4 border-l-blue-400"):
                                with Row(gap=2, css_class="items-start justify-between"):
                                    with Column(gap=0):
                                        Text(event.title, css_class="text-sm font-medium")
                                        Muted(event.location, css_class="text-xs") if event.location else None
                                    Badge(f"{start}–{end}", variant="outline", css_class="text-xs shrink-0")
                else:
                    Muted("No events scheduled today 🎉", css_class="text-sm")

            # Top News
            with Card(css_class="p-4"):
                with Row(gap=2, css_class="items-center mb-3"):
                    Text("📰", css_class="text-lg")
                    Heading("Top Stories", css_class="text-base font-semibold")

                with Column(gap=2):
                    for item in news[:5]:
                        with Card(css_class="p-3"):
                            with Row(gap=2, css_class="items-start justify-between"):
                                with Column(gap=1, css_class="flex-1"):
                                    if item.url:
                                        Link(
                                            item.headline,
                                            href=item.url,
                                            target="_blank",
                                            css_class="text-sm font-medium leading-tight hover:underline",
                                        )
                                    else:
                                        Text(item.headline, css_class="text-sm font-medium leading-tight")
                                    if item.summary:
                                        Muted(item.summary[:120] + "..." if len(item.summary) > 120 else item.summary,
                                              css_class="text-xs")
                                Badge(item.source, variant="outline", css_class="text-xs shrink-0")

        # Right column: Tasks + Habits
        with Column(gap=4):

            # Tasks Due Today
            with Card(css_class="p-4"):
                today_iso = date.today().isoformat()
                due_today = [t for t in tasks if t.due_date == today_iso]
                pending = [t for t in due_today if not t.done]
                done = [t for t in due_today if t.done]

                with Row(gap=2, css_class="items-center mb-3"):
                    Text("✅", css_class="text-lg")
                    Heading("Tasks Due Today", css_class="text-base font-semibold")
                    if pending:
                        Badge(str(len(pending)), variant="warning")
                    else:
                        Badge("All done!", variant="success")

                if due_today:
                    with Column(gap=1):
                        for task in due_today:
                            prio_variant = {"high": "destructive", "medium": "warning", "low": "secondary"}.get(task.priority, "secondary")
                            with Row(gap=2, css_class="items-center p-2 rounded-md hover:bg-muted"):
                                Text("✓" if task.done else "○", css_class=f"text-sm {'text-green-500' if task.done else 'text-muted-foreground'}")
                                Text(task.title, css_class=f"text-sm flex-1 {'line-through text-muted-foreground' if task.done else ''}")
                                Badge(task.priority, variant=prio_variant, css_class="text-xs")
                else:
                    Muted("No tasks due today", css_class="text-sm")

            # Habit Streaks
            with Card(css_class="p-4"):
                with Row(gap=2, css_class="items-center mb-3"):
                    Text("🔥", css_class="text-lg")
                    Heading("Habit Streaks", css_class="text-base font-semibold")

                with Grid(columns=1, gap=2):
                    for habit in habits:
                        done_badge_variant = "success" if habit.done_today else "outline"
                        done_text = "Done ✓" if habit.done_today else "Not done"
                        with Card(css_class="p-2"):
                            with Row(gap=2, css_class="items-center justify-between"):
                                with Column(gap=0, css_class="flex-1"):
                                    Text(habit.name, css_class="text-sm font-medium")
                                    Muted(habit.goal, css_class="text-xs") if habit.goal else None
                                with Row(gap=2, css_class="items-center shrink-0"):
                                    with Row(gap=1, css_class="items-center"):
                                        Text("🔥", css_class="text-xs")
                                        Text(str(habit.streak), css_class="text-sm font-bold")
                                    Badge(done_text, variant=done_badge_variant, css_class="text-xs")
