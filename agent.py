import asyncio
import os
import sys
from datetime import date
from pathlib import Path

import anthropic
from dotenv import load_dotenv
from mcp import Client, StdioServerParameters

load_dotenv()

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
MAX_STEPS = 10
SYSTEM_PROMPT = (
    "You are a heat-aware planning assistant. Use the temperature tools for every fact "
    "about temperature; never guess numbers. Today's date is {today}. "
    "Answer briefly and give concrete times and temperatures."
)
DEFAULT_QUESTION = "Which is hotter right now, Baku or Dubai, and by how much?"

SERVER = StdioServerParameters(
    command=sys.executable,
    args=[str(Path(__file__).parent / "server.py")],
)


def tool_result_text(result) -> str:
    return "\n".join(block.text for block in result.content if getattr(block, "text", None))


async def run_agent(question: str) -> str:
    llm = anthropic.AsyncAnthropic()

    async with Client(SERVER) as mcp:
        listed = await mcp.list_tools()
        tools = [
            {"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
            for t in listed.tools
        ]
        print(f"[mcp] tools: {', '.join(t['name'] for t in tools)}")

        system = SYSTEM_PROMPT.format(today=date.today().isoformat())
        messages = [{"role": "user", "content": question}]

        for _ in range(MAX_STEPS):
            response = await llm.messages.create(
                model=MODEL, max_tokens=1024, system=system, tools=tools, messages=messages,
            )
            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason != "tool_use":
                return "".join(b.text for b in response.content if b.type == "text")

            results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                print(f"[tool] {block.name}({block.input})")
                result = await mcp.call_tool(block.name, block.input)
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": tool_result_text(result),
                    "is_error": bool(result.is_error),
                })
            messages.append({"role": "user", "content": results})

    return f"Stopped after {MAX_STEPS} steps without a final answer."


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or DEFAULT_QUESTION
    print(asyncio.run(run_agent(question)))
