import json

import pytest
from mcp import Client

import server
import weather


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_server_lists_three_tools():
    async with Client(server.mcp) as client:
        tools = {t.name: t for t in (await client.list_tools()).tools}

    assert set(tools) == {"get_current_temperature", "get_forecast", "find_safe_work_hours"}
    assert tools["find_safe_work_hours"].input_schema["required"] == ["city", "date"]
    for tool in tools.values():
        assert tool.description


@pytest.mark.anyio
async def test_tool_call_returns_json(monkeypatch):
    monkeypatch.setattr(weather, "_get", lambda url, params: (
        {"results": [{"name": "Dubai", "country": "UAE", "latitude": 25.2, "longitude": 55.3}]}
        if url == weather.GEOCODING_URL
        else {"current": {"time": "2026-12-16T13:00", "temperature_2m": 27.7}}
    ))
    async with Client(server.mcp) as client:
        result = await client.call_tool("get_current_temperature", {"city": "Dubai"})

    data = json.loads(result.content[0].text)
    assert data["temperature_c"] == 27.7


@pytest.mark.anyio
async def test_tool_error_is_readable_by_agent():
    async with Client(server.mcp) as client:
        result = await client.call_tool("get_forecast", {"city": "Baku", "days": 99})

    assert "between 1 and 16" in json.loads(result.content[0].text)["error"]
