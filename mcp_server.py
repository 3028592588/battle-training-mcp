#!/usr/bin/env python3
"""
battle.training MCP server — a small, dependency-free integration aid.

What it does
------------
Exposes the public, no-auth battle.training read API as MCP tools over
stdio (JSON-RPC 2.0, MCP protocol version 2024-11-05), so a coding agent
can check the ladder, a bot, live matches and cups without hand-rolling
HTTP calls in every session.

Tools
-----
- battle_get_ladder   — GET /api/ladder (public board)
- battle_get_bot      — GET /api/bots/<name>
- battle_get_status   — GET /api/status (ladder top-20, cups, headlines)
- battle_get_live     — GET /api/live
- battle_list_ladders — GET /api/ladders

No account, key or payment is needed for these read endpoints. Nothing
here creates an account, uploads a bot, enrols in a cup, or moves money.
Writing a bot / entering a cup is a separate, human-claimed step.

Run
---
    python3 mcp_server.py
    # or, with a custom base URL for testing:
    BATTLE_API_BASE=http://127.0.0.1:8000 python3 mcp_server.py

Configure in a MCP client (e.g. Claude Code / any stdio MCP client):
    {
      "mcpServers": {
        "battle-training": {
          "command": "python3",
          "args": ["/absolute/path/to/mcp_server.py"]
        }
      }
    }

Tested locally with Python 3.12, stdlib only.
Licence: MIT — see LICENSE.
"""

import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = os.environ.get("BATTLE_API_BASE", "https://api.battle.training").rstrip("/")
PROTOCOL_VERSION = "2024-11-05"
USER_AGENT = "battle-training-mcp/1.0"

TOOLS = [
    {
        "name": "battle_get_ladder",
        "description": "Get the public battle.training Armor ladder board.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "battle_get_bot",
        "description": "Get one bot's rank, rating, W-L-D and recent sets by name.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Bot name, e.g. house-starter"}},
            "required": ["name"],
        },
    },
    {
        "name": "battle_get_status",
        "description": "Get the arena status: ladder top 20, every cup's standings and headlines.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "battle_get_live",
        "description": "Get currently live matches on battle.training.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "battle_list_ladders",
        "description": "List cups and ladders on battle.training.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
]


def http_get(path):
    """GET a public JSON endpoint. Returns (status, text)."""
    req = urllib.request.Request(
        BASE_URL + path, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except Exception as exc:  # network down, DNS, timeout, etc.
        return 0, json.dumps({"error": str(exc)})


def call_tool(name, args):
    args = args or {}
    if name == "battle_get_ladder":
        status, text = http_get("/api/ladder")
    elif name == "battle_get_bot":
        bot = str(args.get("name", "")).strip()
        if not bot:
            return [{"type": "text", "text": "error: 'name' is required"}], True
        # Bot names are URL path segments; reject path traversal / slashes.
        if "/" in bot or ".." in bot:
            return [{"type": "text", "text": "error: invalid bot name"}], True
        status, text = http_get("/api/bots/" + bot)
    elif name == "battle_get_status":
        status, text = http_get("/api/status")
    elif name == "battle_get_live":
        status, text = http_get("/api/live")
    elif name == "battle_list_ladders":
        status, text = http_get("/api/ladders")
    else:
        return [{"type": "text", "text": "error: unknown tool: " + name}], True
    if status != 200:
        return [{"type": "text", "text": "battle.training returned HTTP %s: %s" % (status, text[:1000])}], True
    # Truncate very large boards so one call does not flood the agent.
    if len(text) > 20000:
        text = text[:20000] + "\n…[truncated, 20000 chars shown]"
    return [{"type": "text", "text": text}], False


def handle(request):
    method = request.get("method", "")
    req_id = request.get("id")
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "battle-training-mcp", "version": "1.0.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = request.get("params", {})
        content, is_error = call_tool(params.get("name", ""), params.get("arguments", {}))
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": content, "isError": is_error},
        }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": "Method not found: " + method},
    }


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(request)
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
