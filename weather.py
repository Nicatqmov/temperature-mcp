from datetime import date as date_cls

import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT_SECONDS = 10
MAX_FORECAST_DAYS = 16


def _get(url: str, params: dict) -> dict:
    response = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.json()


def geocode(city: str) -> dict:
    if not city or not city.strip():
        return {"error": "City name is empty. Pass a city such as 'Baku' or 'Dubai'."}

    data = _get(GEOCODING_URL, {"name": city.strip(), "count": 1})
    results = data.get("results")
    if not results:
        return {"error": f"City '{city}' not found. Try a different spelling or a larger nearby city."}

    place = results[0]
    return {
        "city": place["name"],
        "country": place.get("country"),
        "latitude": place["latitude"],
        "longitude": place["longitude"],
    }


def get_current_temperature(city: str) -> dict:
    place = geocode(city)
    if "error" in place:
        return place

    data = _get(FORECAST_URL, {
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "current": "temperature_2m",
        "timezone": "auto",
    })
    return {
        "city": place["city"],
        "country": place["country"],
        "temperature_c": data["current"]["temperature_2m"],
        "observed_at": data["current"]["time"],
    }


def get_forecast(city: str, days: int = 7) -> dict:
    if not 1 <= days <= MAX_FORECAST_DAYS:
        return {"error": f"days must be between 1 and {MAX_FORECAST_DAYS}, got {days}."}

    place = geocode(city)
    if "error" in place:
        return place

    data = _get(FORECAST_URL, {
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "daily": "temperature_2m_max,temperature_2m_min",
        "forecast_days": days,
        "timezone": "auto",
    })
    daily = data["daily"]
    return {
        "city": place["city"],
        "country": place["country"],
        "days": [
            {"date": d, "min_c": lo, "max_c": hi}
            for d, lo, hi in zip(daily["time"], daily["temperature_2m_min"], daily["temperature_2m_max"])
        ],
    }


def find_safe_work_hours(city: str, date: str, max_temp_c: float = 35.0) -> dict:
    try:
        day = date_cls.fromisoformat(date)
    except ValueError:
        return {"error": f"Invalid date '{date}'. Use the format YYYY-MM-DD, e.g. 2027-01-15."}

    days_ahead = (day - date_cls.today()).days
    if not 0 <= days_ahead < MAX_FORECAST_DAYS:
        return {"error": f"Date must be between today and {MAX_FORECAST_DAYS - 1} days ahead (forecast limit)."}

    place = geocode(city)
    if "error" in place:
        return place

    data = _get(FORECAST_URL, {
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "hourly": "temperature_2m",
        "start_date": date,
        "end_date": date,
        "timezone": "auto",
    })
    hourly = data["hourly"]
    hours = list(zip(hourly["time"], hourly["temperature_2m"]))
    safe = [{"time": t[-5:], "temperature_c": temp} for t, temp in hours if temp <= max_temp_c]
    peak_time, peak_temp = max(hours, key=lambda h: h[1])

    return {
        "city": place["city"],
        "country": place["country"],
        "date": date,
        "max_temp_c": max_temp_c,
        "safe_hours": safe,
        "unsafe_hour_count": len(hours) - len(safe),
        "peak": {"time": peak_time[-5:], "temperature_c": peak_temp},
    }
