from typing import Any
import httpx
import json
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("weather")

### The rest of your code goes between here...

# Constants
OPENMETEO_API_BASE = "https://api.open-meteo.com/v1"
USER_AGENT = "weather-app/1.0"
OPENMETEO_GEOCODING_BASE = "https://geocoding-api.open-meteo.com/v1"


# Helper function to make a request to the Open-Meteo API
async def make_openmeteo_request(url: str) -> dict[str, Any] | None:
    """Make a request to the Open-Meteo API with proper error handling."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json"
    }
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, headers=headers, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None


@mcp.tool()
async def get_current_weather(latitude: float, longitude: float) -> str:
    """Get current weather for a location.

    Args:
        latitude: Latitude of the location
        longitude: Longitude of the location
    """
    url = f"{OPENMETEO_API_BASE}/forecast?latitude={latitude}&longitude={longitude}&current=temperature_2m,is_day,showers,cloud_cover,wind_speed_10m,wind_direction_10m,pressure_msl,snowfall,precipitation,relative_humidity_2m,apparent_temperature,rain,weather_code,surface_pressure,wind_gusts_10m"

    data = await make_openmeteo_request(url)

    if not data:
        return "Unable to fetch current weather data for this location."

    return json.dumps(data)

@mcp.tool()
async def get_forecast(latitude: float, longitude: float, days: int = 7) -> str:
    """Get weather forecast for a location.

    Args:
        latitude: Latitude of the location
        longitude: Longitude of the location
        days: Number of days to forecast (1-16, default is 7)
    """
    # Clamp days between 1 and 16 (Open-Meteo's max)
    days = max(1, min(days, 16))

    url = (
        f"{OPENMETEO_API_BASE}/forecast"
        f"?latitude={latitude}&longitude={longitude}"
        f"&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,"
        f"rain_sum,snowfall_sum,precipitation_hours,wind_speed_10m_max,"
        f"wind_gusts_10m_max,wind_direction_10m_dominant,weather_code"
        f"&forecast_days={days}"
    )

    data = await make_openmeteo_request(url)

    if not data:
        return "Unable to fetch forecast data for this location."

    return json.dumps(data)

@mcp.tool()
async def get_location(name: str) -> str:
    """Get latitude and longitude for a location by name using the Open-Meteo Geocoding API.
    Always use this tool first before calling get_current_weather or get_forecast,
    to get accurate coordinates for the specified location.

    Args:
        name: Name of the location to search for (e.g. "Oslo", "New York", "Tokyo")
    """
    url = f"{OPENMETEO_GEOCODING_BASE}/search?name={name}&count=1&language=en&format=json"

    data = await make_openmeteo_request(url)

    if not data or "results" not in data or len(data["results"]) == 0:
        return f"No location found for '{name}'."

    result = data["results"][0]

    location = {
        "name": result.get("name"),
        "country": result.get("country"),
        "latitude": result.get("latitude"),
        "longitude": result.get("longitude"),
        "timezone": result.get("timezone"),
    }

    return json.dumps(location)

if __name__ == "__main__":
    # Initialize and run the server
    mcp.run(transport='stdio')