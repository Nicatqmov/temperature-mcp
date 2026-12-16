from mcp.server.mcpserver import MCPServer

import weather

mcp = MCPServer(
    "temperature",
    instructions=(
        "Live air temperature data (°C, measured 2 m above ground) from Open-Meteo. "
        "Use get_current_temperature for 'now', get_forecast for the coming days, and "
        "find_safe_work_hours to plan outdoor work around heat."
    ),
)


@mcp.tool()
def get_current_temperature(city: str) -> dict:
    """Get the current air temperature in °C for a city.

    Args:
        city: City name, e.g. "Baku" or "Dubai". Add the country if the name is ambiguous.
    """
    return weather.get_current_temperature(city)


@mcp.tool()
def get_forecast(city: str, days: int = 7) -> dict:
    """Get the daily minimum and maximum temperature in °C for the next 1-16 days.

    Args:
        city: City name, e.g. "Baku".
        days: Number of days to forecast, 1-16. Default 7.
    """
    return weather.get_forecast(city, days)


@mcp.tool()
def find_safe_work_hours(city: str, date: str, max_temp_c: float = 35.0) -> dict:
    """Find the hours on a given day when the forecast temperature stays at or below a limit.

    Use this for heat-aware planning: outdoor work shifts, deliveries, events, maintenance.
    Returns the safe hours (local time), how many hours exceed the limit, and the day's peak.

    Args:
        city: City name, e.g. "Dubai".
        date: Day to check, format YYYY-MM-DD, from today up to 15 days ahead.
        max_temp_c: Highest acceptable temperature in °C. Default 35.
    """
    return weather.find_safe_work_hours(city, date, max_temp_c)


if __name__ == "__main__":
    mcp.run()
