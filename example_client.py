#!/usr/bin/env python3
"""Example client for the battle.training MCP server.

Spawns mcp_server.py over stdio, runs the MCP initialize
handshake, lists tools, and calls one read-only tool.
No account, key, or payment is involved.

Usage:
    python3 example_client.py --dry-run
    python3 example_client.py battle_get_status
    python3 example_client.py battle_get_ladder
"""
import argparse
import json
import subprocess
import sys


def send(proc, payload):
    line = json.dumps(payload)
    proc.stdin.write(line + "\n")
    proc.stdin.flush()


def recv(proc):
    line = proc.stdout.readline()
    if not line:
        raise RuntimeError("MCP server closed stdout")
    return json.loads(line)


def call_tool(proc, request_id, name, arguments=None):
    send(proc, {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments or {}},
    })
    return recv(proc)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", nargs="?", default="battle_get_status")
    parser.add_argument("--dry-run", action="store_true",
                        help="print requests without spawning the server")
    args = parser.parse_args(argv)

    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "example-client",
                                   "version": "0.1.0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ]
    if args.dry_run:
        for req in requests:
            print(json.dumps(req))
        print(json.dumps({"tool": args.tool, "arguments": {}}))
        return 0

    proc = subprocess.Popen(
        [sys.executable, "mcp_server.py"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )
    try:
        send(proc, requests[0])
        print(json.dumps(recv(proc), indent=2))
        send(proc, requests[1])
        send(proc, requests[2])
        tools = recv(proc)
        names = [t["name"] for t in tools["result"]["tools"]]
        print("tools:", ", ".join(names))
        if args.tool not in names:
            print(f"unknown tool: {args.tool}", file=sys.stderr)
            return 2
        result = call_tool(proc, 3, args.tool)
        print(json.dumps(result, indent=2)[:4000])
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
