from datetime import date, timedelta

import pytest

import weather

BAKU = {"results": [{"name": "Baku", "country": "Azerbaijan", "latitude": 40.38, "longitude": 49.89}]}


@pytest.fixture
def fake_api(monkeypatch):
    responses = {}

    def fake_get(url, params):
        return responses[url](params) if callable(responses[url]) else responses[url]

    monkeypatch.setattr(weather, "_get", fake_get)
    return responses


def test_geocode_found(fake_api):
    fake_api[weather.GEOCODING_URL] = BAKU
    assert weather.geocode("Baku") == {
        "city": "Baku", "country": "Azerbaijan", "latitude": 40.38, "longitude": 49.89,
    }


def test_geocode_not_found_returns_helpful_error(fake_api):
    fake_api[weather.GEOCODING_URL] = {"generationtime_ms": 0.4}
    result = weather.geocode("Xyzabc")
    assert "not found" in result["error"]
    assert "Try a different spelling" in result["error"]


def test_geocode_empty_city():
    assert "empty" in weather.geocode("  ")["error"]


def test_current_temperature(fake_api):
    fake_api[weather.GEOCODING_URL] = BAKU
    fake_api[weather.FORECAST_URL] = {"current": {"time": "2026-12-16T13:00", "temperature_2m": 9.5}}
    result = weather.get_current_temperature("Baku")
    assert result["temperature_c"] == 9.5
    assert result["country"] == "Azerbaijan"


def test_current_temperature_passes_geocode_error_through(fake_api):
    fake_api[weather.GEOCODING_URL] = {}
    assert "error" in weather.get_current_temperature("Nowhere")


def test_forecast(fake_api):
    fake_api[weather.GEOCODING_URL] = BAKU
    fake_api[weather.FORECAST_URL] = {"daily": {
        "time": ["2026-12-17", "2026-12-18"],
        "temperature_2m_min": [4.0, 5.5],
        "temperature_2m_max": [11.0, 12.5],
    }}
    result = weather.get_forecast("Baku", days=2)
    assert result["days"] == [
        {"date": "2026-12-17", "min_c": 4.0, "max_c": 11.0},
        {"date": "2026-12-18", "min_c": 5.5, "max_c": 12.5},
    ]


@pytest.mark.parametrize("days", [0, 17, -3])
def test_forecast_rejects_bad_days(days):
    assert "between 1 and 16" in weather.get_forecast("Baku", days)["error"]


def test_safe_work_hours(fake_api):
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    fake_api[weather.GEOCODING_URL] = BAKU
    fake_api[weather.FORECAST_URL] = {"hourly": {
        "time": [f"{tomorrow}T{h:02d}:00" for h in (8, 12, 15, 18)],
        "temperature_2m": [29.0, 37.5, 41.0, 33.0],
    }}
    result = weather.find_safe_work_hours("Baku", tomorrow, max_temp_c=35)
    assert [h["time"] for h in result["safe_hours"]] == ["08:00", "18:00"]
    assert result["unsafe_hour_count"] == 2
    assert result["peak"] == {"time": "15:00", "temperature_c": 41.0}


@pytest.mark.parametrize("bad_date, message", [
    ("15-01-2027", "YYYY-MM-DD"),
    ("2001-01-01", "between today"),
    ((date.today() + timedelta(days=40)).isoformat(), "between today"),
])
def test_safe_work_hours_rejects_bad_dates(bad_date, message):
    assert message in weather.find_safe_work_hours("Baku", bad_date)["error"]
