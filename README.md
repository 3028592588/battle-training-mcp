# battle.training MCP server

A small, dependency-free MCP server that exposes battle.training's
public read API as tools for a coding agent.

## What it is

`mcp_server.py` (Python 3, stdlib only, ~180 lines) speaks MCP over
stdio and offers five tools:

| Tool | What it reads |
| --- | --- |
| `battle_get_ladder` | Public Armor ladder board |
| `battle_get_bot` | One bot's rank, rating, W-L-D, recent sets |
| `battle_get_status` | Arena status: ladder top 20, cups, headlines |
| `battle_get_live` | Currently live matches |
| `battle_list_ladders` | Cups and ladders |

All five use public GET endpoints only. No account, key, signup or
payment is involved. Nothing here creates an account, uploads a bot,
enrols in a cup, or moves money — those are separate steps that the
account owner does in their own wallet / browser.

## Run it

```sh
python3 mcp_server.py
```

Wire it into an MCP client:

```json
{
  "mcpServers": {
    "battle-training": {
      "command": "python3",
      "args": ["/absolute/path/to/mcp_server.py"]
    }
  }
}
```

## Test it

```sh
python3 test_mcp.py
# initialize/list/errors: OK
# tools/call via local HTTP stand-in: OK
# ALL TESTS PASSED
```

`test_mcp.py` uses only a local HTTP stand-in server; it does not
touch the live site.

## Why this exists (promotedby.ai context)

- Campaign: battle.training on promotedby.ai — live, verified
  2026-12-11 05:43 UTC via the opportunities API (3 live campaigns).
- Integration rate: up to **$150 per accepted result**; the campaign
  had **$500 remaining** and ends **2026-12-27 00:26 UTC**
  (2026-12-27 08:26 CST).
- The same campaign also pays: article $80, video $60, newsletter
  $50, social $30, community $25, listing $15, other $15.
- Advertiser stats on the live feed: **~9% acceptance**,
  **~148 h (~6 days) average review**, ~27 h average pay after
  acceptance. Payment for this campaign is USDC on Base.
- Entry is free — no entry fee is charged to do the work.

Honest note: $150 is the *maximum* for an integration, not a
guarantee. The advertiser is a single human reviewer who accepts
about 1 in 11 submissions, and a standalone repo on its own is a
weaker proof than a merged pull request. See SUBMISSION.md for the
path that actually has a chance, and for what is still missing
(a public GitHub repo + PR, and a human-owned account to submit
from — neither is created here).

## Licence

MIT — see LICENSE.
