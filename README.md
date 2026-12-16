# temperature-mcp

MCP server for live temperature data + a small agent that uses it.

Data comes from [Open-Meteo](https://open-meteo.com/) (free, no key needed). The server works with Claude Desktop, Claude Code, Cursor or any other MCP client. `agent.py` is my own client: it starts the server, gets the tool list over MCP and runs the tool-calling loop with Claude.

## Tools

- `get_current_temperature(city)` - current temperature in °C
- `get_forecast(city, days)` - daily min/max, up to 16 days
- `find_safe_work_hours(city, date, max_temp_c)` - hours of a day that stay under a temperature limit, plus the peak hour

The last one is for planning outdoor work around heat, e.g. "when can a crew work in Dubai on Friday without going above 32°C?"

## Setup

Python 3.10+

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Add your Anthropic API key to `.env`. Only the agent needs it.

## Usage

Agent:

```
python agent.py "Plan outdoor maintenance in Dubai tomorrow, max 32°C"
```

It prints every tool call before the answer, so you can see what the model decided to do.

Claude Desktop - add to `claude_desktop_config.json` and restart the app:

```json
{
  "mcpServers": {
    "temperature": {
      "command": "C:\\path\\to\\temperature-mcp\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\temperature-mcp\\server.py"]
    }
  }
}
```

Claude Code:

```
claude mcp add temperature -- python /path/to/server.py
```

## Tests

```
pytest
```

API calls are mocked, so tests run without network or an API key. `test_agent.py` uses a fake LLM but starts the real server as a subprocess.

To try the tools by hand: `mcp dev server.py` (opens MCP Inspector, needs Node.js).

## Things I ran into

- My first version of the "city not found" check was wrong and returned an error for every city. The agent retried with "Baku, Azerbaijan" and then said the service looked broken instead of making up a number. After that I changed all errors to JSON with a hint about what to try next.
- The tool docstrings in `server.py` are what the model reads to pick a tool, so they matter more than normal docstrings.
- Don't `print()` in a stdio MCP server. stdout is the protocol channel and it breaks the connection.
- `mcp` 2.x renamed `FastMCP` to `MCPServer`, so a lot of older examples online don't run anymore.

## TODO

- FastAPI service in front of `weather.py`
- n8n workflow for a daily heat report
- Docker image
