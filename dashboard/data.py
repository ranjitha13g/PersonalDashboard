"""External data providers: weather (Open-Meteo), news (BBC RSS).

All functions are synchronous (httpx sync) to keep things simple alongside
the async FastAPI server — they are called from a thread pool executor.
"""
from __future__ import annotations
import httpx
import feedparser
from datetime import date, timedelta
from dashboard.models import WeatherData, ForecastDay, NewsItem, SocialData

# ── Weather via Open-Meteo (free, no key) ─────────────────────────────────────

_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
_WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

_WMO_CODES = {
    0: "Clear Sky", 1: "Mainly Clear", 2: "Partly Cloudy", 3: "Overcast",
    45: "Foggy", 48: "Icy Fog",
    51: "Light Drizzle", 53: "Moderate Drizzle", 55: "Dense Drizzle",
    61: "Slight Rain", 63: "Moderate Rain", 65: "Heavy Rain",
    71: "Slight Snow", 73: "Moderate Snow", 75: "Heavy Snow",
    80: "Slight Showers", 81: "Moderate Showers", 82: "Violent Showers",
    95: "Thunderstorm", 99: "Thunderstorm w/ Hail",
}


def get_weather(city: str = "Bangalore") -> WeatherData:
    """Fetch current weather + 5-day forecast from Open-Meteo."""
    try:
        # Step 1: geocode
        geo = httpx.get(
            _GEOCODE_URL,
            params={"name": city, "count": 1, "language": "en", "format": "json"},
            timeout=10,
        ).json()
        if not geo.get("results"):
            raise ValueError(f"City not found: {city}")
        loc = geo["results"][0]
        lat, lon = loc["latitude"], loc["longitude"]
        city_name = loc.get("name", city)

        # Step 2: fetch weather
        today = date.today()
        end_date = today + timedelta(days=5)
        params = {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,apparent_temperature,weathercode,relative_humidity_2m,wind_speed_10m,uv_index",
            "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_sum",
            "timezone": "auto",
            "start_date": today.isoformat(),
            "end_date": end_date.isoformat(),
            "wind_speed_unit": "kmh",
        }
        data = httpx.get(_WEATHER_URL, params=params, timeout=10).json()
        curr = data.get("current", {})
        daily = data.get("daily", {})

        forecast = []
        for i in range(len(daily.get("time", []))):
            wmo = daily["weathercode"][i] if i < len(daily.get("weathercode", [])) else 0
            forecast.append(ForecastDay(
                date=daily["time"][i],
                max_temp_c=daily["temperature_2m_max"][i],
                min_temp_c=daily["temperature_2m_min"][i],
                condition=_WMO_CODES.get(wmo, "Unknown"),
                precipitation_mm=daily["precipitation_sum"][i] if "precipitation_sum" in daily else 0.0,
            ))

        wmo_curr = curr.get("weathercode", 0)
        return WeatherData(
            city=city_name,
            temp_c=round(curr.get("temperature_2m", 0), 1),
            feels_like_c=round(curr.get("apparent_temperature", 0), 1),
            condition=_WMO_CODES.get(wmo_curr, "Unknown"),
            humidity=int(curr.get("relative_humidity_2m", 0)),
            wind_kph=round(curr.get("wind_speed_10m", 0), 1),
            uv_index=round(curr.get("uv_index", 0), 1),
            forecast=forecast,
        )
    except Exception as exc:
        return WeatherData(
            city=city,
            temp_c=22.0, feels_like_c=21.0,
            condition="Partly Cloudy",
            humidity=55, wind_kph=14.0, uv_index=4.0,
            forecast=[
                ForecastDay(date=(date.today() + timedelta(days=i)).isoformat(),
                            max_temp_c=22+i, min_temp_c=15+i,
                            condition="Partly Cloudy")
                for i in range(5)
            ],
        )


# ── News via BBC RSS (free, no key) ──────────────────────────────────────────

_RSS_FEEDS = {
    "world":       "http://feeds.bbci.co.uk/news/world/rss.xml",
    "technology":  "http://feeds.bbci.co.uk/news/technology/rss.xml",
    "science":     "http://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
    "business":    "http://feeds.bbci.co.uk/news/business/rss.xml",
    "top":         "http://feeds.bbci.co.uk/news/rss.xml",
}


def get_news(category: str = "top", limit: int = 5) -> list[NewsItem]:
    """Fetch news headlines from BBC RSS feeds."""
    url = _RSS_FEEDS.get(category.lower(), _RSS_FEEDS["top"])
    try:
        feed = feedparser.parse(url)
        items = []
        for entry in feed.entries[:limit]:
            summary = entry.get("summary", "")
            # Strip HTML tags from summary
            import re
            summary = re.sub(r"<[^>]+>", "", summary).strip()
            items.append(NewsItem(
                headline=entry.get("title", ""),
                source="BBC News",
                url=entry.get("link", ""),
                summary=summary[:200] if summary else "",
                published_at=entry.get("published", ""),
            ))
        return items
    except Exception:
        return [
            NewsItem(
                headline=f"Sample headline {i+1}",
                source="BBC News",
                url="https://bbc.com/news",
                summary="News content unavailable — check your internet connection.",
            )
            for i in range(limit)
        ]


# ── Social data (simulated) ──────────────────────────────────────────────────

def get_social_data() -> SocialData:
    """Return simulated social stats."""
    return SocialData(
        messages_sent=34,
        connections=248,
        events_attended=2,
        upcoming_events=3,
    )
