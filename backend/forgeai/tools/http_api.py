"""
Tool: Keyless HTTP API — Open-Meteo Weather
Fetches current weather data without any API key.
Only attached to agents whose brief explicitly needs weather information.
"""

from __future__ import annotations

from typing import Any

import httpx


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# WMO weather codes
WMO_CODES: dict[int, str] = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 48: "Icy fog", 51: "Light drizzle", 53: "Moderate drizzle",
    55: "Dense drizzle", 61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail",
}


def get_weather(latitude: float, longitude: float, location_name: str = "") -> dict[str, Any]:
    """
    Fetch current weather for given coordinates using Open-Meteo (keyless).

    Args:
        latitude     : WGS84 latitude
        longitude    : WGS84 longitude
        location_name: Optional human-readable name for the location

    Returns:
        dict with current temperature, wind speed, weather condition
    """
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": [
            "temperature_2m",
            "wind_speed_10m",
            "weathercode",
            "relative_humidity_2m",
        ],
        "wind_speed_unit": "kmh",
        "timezone": "auto",
    }

    try:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(OPEN_METEO_URL, params=params)
            response.raise_for_status()
            data = response.json()

        current = data.get("current", {})
        wmo_code = int(current.get("weathercode", 0))

        return {
            "location": location_name or f"{latitude:.2f}°, {longitude:.2f}°",
            "temperature_celsius": current.get("temperature_2m"),
            "wind_speed_kmh": current.get("wind_speed_10m"),
            "humidity_percent": current.get("relative_humidity_2m"),
            "condition": WMO_CODES.get(wmo_code, "Unknown"),
            "condition_code": wmo_code,
            "timezone": data.get("timezone", "UTC"),
        }

    except httpx.HTTPStatusError as exc:
        return {"error": f"HTTP {exc.response.status_code}: {exc.response.text}"}
    except httpx.TimeoutException:
        return {"error": "Weather API request timed out"}
    except Exception as exc:
        return {"error": str(exc)}


TOOL_SPEC = {
    "name": "weather",
    "description": (
        "Fetch current weather conditions for any location. "
        "Uses Open-Meteo — no API key required."
    ),
    "when_to_use": (
        "Brief EXPLICITLY mentions: weather, temperature, wind, storm, climate, "
        "sea conditions, port weather. Do NOT attach for general assistants."
    ),
    "parameters": {
        "latitude": "Latitude in decimal degrees",
        "longitude": "Longitude in decimal degrees",
        "location_name": "Optional human-readable location name",
    },
    "invoke": get_weather,
}
