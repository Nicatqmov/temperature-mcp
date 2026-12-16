from types import SimpleNamespace

import pytest

import agent


@pytest.fixture
def anyio_backend():
    return "asyncio"


def text(t):
    return SimpleNamespace(type="text", text=t)


def tool_use(id_, name, args):
    return SimpleNamespace(type="tool_use", id=id_, name=name, input=args)


class FakeLLM:
    def __init__(self):
        self.calls = []
        self.messages = SimpleNamespace(create=self.create)

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        if len(self.calls) == 1:
            return SimpleNamespace(stop_reason="tool_use",
                                   content=[tool_use("t1", "get_forecast", {"city": "Baku", "days": 99})])
        tool_result = kwargs["messages"][-1]["content"][0]["content"]
        return SimpleNamespace(stop_reason="end_turn", content=[text(f"Tool said: {tool_result}")])


@pytest.mark.anyio
async def test_agent_discovers_tools_and_feeds_results_back(monkeypatch):
    fake = FakeLLM()
    monkeypatch.setattr(agent.anthropic, "AsyncAnthropic", lambda: fake)

    answer = await agent.run_agent("Forecast for Baku?")

    sent_tools = {t["name"] for t in fake.calls[0]["tools"]}
    assert sent_tools == {"get_current_temperature", "get_forecast", "find_safe_work_hours"}
    assert "between 1 and 16" in answer
