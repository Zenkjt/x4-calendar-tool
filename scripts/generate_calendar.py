#!/usr/bin/env python3
"""Generate the daily JSON payload consumed by the CrossPoint X4 Home screen."""

import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import vnlunar

ROOT = Path(__file__).resolve().parents[1]
SETTINGS_PATH = ROOT / "config" / "settings.json"
OWNER_PATH = ROOT / "config" / "owner.json"
OUTPUT_PATH = ROOT / "today.json"

DEFAULT_SETTINGS = {
    "city": "Hà Nội",
    "latitude": 21.0285,
    "longitude": 105.8542,
    "timezone": "Asia/Ho_Chi_Minh",
    "countdown": {
        "target_date": "2027-02-06",
        "label": "đến Tết Âm lịch"
    }
}

WEEKDAYS = {
    0: "THỨ HAI",
    1: "THỨ BA",
    2: "THỨ TƯ",
    3: "THỨ NĂM",
    4: "THỨ SÁU",
    5: "THỨ BẢY",
    6: "CHỦ NHẬT",
}

# Open-Meteo weather_code follows WMO interpretation codes.
# The stable icon key is what the X4 firmware should map to its monochrome bitmap.
WMO_ICON_KEYS = {
    0: "clear",
    1: "mainly_clear",
    2: "partly_cloudy",
    3: "overcast",
    45: "fog", 48: "fog",
    51: "drizzle", 53: "drizzle", 55: "drizzle",
    56: "freezing_drizzle", 57: "freezing_drizzle",
    61: "rain", 63: "rain", 65: "heavy_rain",
    66: "freezing_rain", 67: "freezing_rain",
    71: "snow", 73: "snow", 75: "heavy_snow", 77: "snow_grains",
    80: "rain_showers", 81: "rain_showers", 82: "heavy_rain_showers",
    85: "snow_showers", 86: "heavy_snow_showers",
    95: "thunderstorm", 96: "thunderstorm_hail", 99: "thunderstorm_hail",
}


def read_object(path, fallback):
    if not path.exists():
        return dict(fallback)
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"{path.relative_to(ROOT)} must contain a JSON object")
    return value


def load_settings():
    raw = read_object(SETTINGS_PATH, DEFAULT_SETTINGS)
    settings = {**DEFAULT_SETTINGS, **raw}
    countdown = raw.get("countdown") or {}
    if not isinstance(countdown, dict):
        raise ValueError("settings.countdown must be a JSON object")
    settings["countdown"] = {**DEFAULT_SETTINGS["countdown"], **countdown}

    city = str(settings["city"]).strip()
    if not city:
        raise ValueError("settings.city must not be empty")
    settings["city"] = city[:40]

    try:
        settings["latitude"] = float(settings["latitude"])
        settings["longitude"] = float(settings["longitude"])
    except (TypeError, ValueError) as exc:
        raise ValueError("latitude and longitude must be numbers") from exc
    if not -90 <= settings["latitude"] <= 90:
        raise ValueError("latitude must be between -90 and 90")
    if not -180 <= settings["longitude"] <= 180:
        raise ValueError("longitude must be between -180 and 180")

    timezone = str(settings["timezone"]).strip()
    ZoneInfo(timezone)  # Validate the IANA timezone.
    settings["timezone"] = timezone

    try:
        target = date.fromisoformat(str(settings["countdown"]["target_date"]))
    except (TypeError, ValueError) as exc:
        raise ValueError("countdown.target_date must use YYYY-MM-DD") from exc
    label = str(settings["countdown"]["label"]).strip()
    if not label:
        raise ValueError("countdown.label must not be empty")
    settings["countdown"] = {
        "target_date": target.isoformat(),
        "label": label[:48],
    }
    return settings


def load_owner():
    owner = read_object(OWNER_PATH, {"name": "", "phone": "", "email": ""})
    return {
        "name": str(owner.get("name", "")).strip()[:48],
        "phone": str(owner.get("phone", "")).strip()[:48],
        "email": str(owner.get("email", "")).strip()[:64],
    }


def fetch_weather(settings, now):
    """Fetch current weather plus today's low/high; failure is non-fatal."""
    params = {
        "latitude": settings["latitude"],
        "longitude": settings["longitude"],
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": settings["timezone"],
        "forecast_days": 1,
    }
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(
        url, headers={"User-Agent": "X4-Calendar-Tool/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            payload = json.loads(response.read().decode("utf-8"))

        current = payload["current"]
        daily = payload["daily"]
        code = int(current["weather_code"])
        return {
            "valid": True,
            "provider": "open-meteo",
            "city": settings["city"],
            "temperature_c": round(float(current["temperature_2m"])),
            "feels_like_c": round(float(current["apparent_temperature"])),
            "minimum_c": round(float(daily["temperature_2m_min"][0])),
            "maximum_c": round(float(daily["temperature_2m_max"][0])),
            "humidity_percent": int(current["relative_humidity_2m"]),
            "weather_code": code,
            "icon": WMO_ICON_KEYS.get(code, "unknown"),
            "observed_at": current.get("time"),
            "updated_at": now.isoformat(),
        }
    except (OSError, TimeoutError, KeyError, TypeError, ValueError, urllib.error.URLError) as exc:
        # Never block calendar/lunar/countdown data because weather is unavailable.
        print(f"Weather unavailable; continuing with calendar data only: {exc}")
        return {
            "valid": False,
            "provider": "open-meteo",
            "city": settings["city"],
            "temperature_c": None,
            "feels_like_c": None,
            "minimum_c": None,
            "maximum_c": None,
            "humidity_percent": None,
            "weather_code": None,
            "icon": "unknown",
            "observed_at": None,
            "updated_at": now.isoformat(),
        }


def make_countdown(settings, today):
    target = date.fromisoformat(settings["countdown"]["target_date"])
    return {
        "days": (target - today).days,
        "target_date": target.isoformat(),
        "label": settings["countdown"]["label"],
        "valid": True,
    }


def generate():
    settings = load_settings()
    now = datetime.now(ZoneInfo(settings["timezone"]))
    today = now.date()
    lunar = vnlunar.get_lunar_date(today.day, today.month, today.year)

    result = {
        "date": today.isoformat(),
        "updated_at": now.isoformat(),
        "timezone": settings["timezone"],
        "calendar": {
            "day": today.day,
            "month": today.month,
            "weekday": now.isoweekday(),
            "weekday_text": WEEKDAYS[now.weekday()],
            "lunar_day": int(lunar["day"]),
            "lunar_month": int(lunar["month"]),
        },
        "weather": fetch_weather(settings, now),
        "countdown": make_countdown(settings, today),
        "owner": load_owner(),
    }

    with OUTPUT_PATH.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    generate()
