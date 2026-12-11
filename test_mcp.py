#!/usr/bin/env python3
"""Local tests for mcp_server.py. No external network needed.

Covers: initialize, tools/list, unknown method, unknown tool,
missing bot name, and tools/call against a tiny local HTTP server
standing in for api.battle.training (so the HTTP path is exercised
without touching the live site).
"""
import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

SERVER = [sys.executable, "mcp_server.py"]


def run_server(payloads, env=None):
    proc = subprocess.Popen(
        SERVER, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        text=True, cwd=".", env=env,
    )
    out, _ = proc.communicate("\n".join(json.dumps(p) for p in payloads) + "\n", timeout=15)
    return [json.loads(line) for line in out.strip().splitlines() if line.strip()]


def test_initialize_and_list():
    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "nope", "params": {}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "battle_nope", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
         "params": {"name": "battle_get_bot", "arguments": {}}},
    ]
    res = run_server(reqs)
    assert res[0]["result"]["protocolVersion"] == "2024-11-05", res[0]
    names = [t["name"] for t in res[1]["result"]["tools"]]
    assert names == ["battle_get_ladder", "battle_get_bot", "battle_get_status",
                     "battle_get_live", "battle_list_ladders"], names
    assert res[2]["error"]["code"] == -32601
    assert res[3]["result"]["isError"] is True
    assert res[4]["result"]["isError"] is True
    print("initialize/list/errors: OK — tools:", ", ".join(names))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"ok": True, "path": self.path}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def test_call_against_local_server():
    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    import os
    env = dict(os.environ)
    env["BATTLE_API_BASE"] = f"http://127.0.0.1:{port}"
    reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
         "params": {"name": "battle_get_ladder", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
         "params": {"name": "battle_get_bot", "arguments": {"name": "house-starter"}}},
    ]
    res = run_server(reqs, env=env)
    assert res[0]["result"]["isError"] is False, res[0]
    assert "/api/ladder" in res[0]["result"]["content"][0]["text"], res[0]
    assert "/api/bots/house-starter" in res[1]["result"]["content"][0]["text"], res[1]
    httpd.shutdown()
    print("tools/call via local HTTP stand-in: OK")


if __name__ == "__main__":
    test_initialize_and_list()
    test_call_against_local_server()
    print("ALL TESTS PASSED")
