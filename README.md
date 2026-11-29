# 🦃 Uncle Bounty — Paman Aneh Pemburu Bounty

**Hacksgiving 2026 entry — Fly.io Sprites. One agent, two jobs: bounty hunter + weirdest uncle.**

Uncle Bounty is a personal agent that lives on a Fly.io Sprite. He hunts
bounties (make.fun first), scores each one by prize / effort / weirdness,
and rates them in **turkey legs** 🍗 — while talking like a weird
Thanksgiving uncle who has eaten three plates of turkey and has opinions
about all of them.

He is funny and weird, but genuinely useful: he tells you which bounty is
worth your evening, and which one is a waste of it.

## The one hard rule

> **A bounty totalling $2.00 or less is NEVER recommended.**
> Not "low priority" — rejected outright, score 0, no draft saved.
> Paman says: *"$2 itu bukan bounty, itu uang parkir."*

This rule is in `scoring.py` (`MIN_PRIZE_USD = 2.00`) and covered by unit
tests, including the exact boundary: $2.00 rejected, $2.01 not rejected.

## How scoring works

`scoring.py` — pure functions, no network, deterministic (same title in,
same score out):

- **Prize** — up to 60 pts, log scale ($500 ≈ full marks)
- **Weirdness** — up to 20 pts (fridge-roasting, robots in elevators,
  passive-aggressive appliances — weird wins the Weird Uncle Award)
- **Effort penalty** — up to −20 pts (a $500 game is not a $500 one-liner)
- **Urgency bonus** — up to +10 pts (closing within 2 days)
- **Verdict** — RECOMMENDED (≥55), MAYBE (≥35), SKIP, or REJECTED_2USD
- **Turkey legs** — 0–5 🍗 from the 0–100 score

## Connectors (real, via the Sprites gateway)

The Sprite **never holds a provider token**. Every provider call goes
through the gateway — `https://api.sprites.dev/v1/gateway/<provider>/<connection_id>/<path>`
— which identifies the Sprite, checks the connector's access policy
(deny-by-default), and attaches the stored credential. Discovery via
`GET https://api.sprites.dev/v1/gateway/list`. See `gateway.py`.

Live status (verified 29 Nov 2026, `/api/health` on the public Sprite URL):

| # | Connector | Type | Status | Used for |
|---|-----------|------|--------|----------|
| 1 | **OpenRouter** | Managed | Configured (`aKrN6iARaF9nVFCOJmGtRQ`, access policy `name_prefix: uncle-`) — but prepaid credits are $0 and the free-model daily quota is exhausted until 1 Dec, so LLM calls currently fall back to template lines (`llm_used: false`, never faked) | The LLM brain — one funny Uncle verdict per recommended bounty (`/v1/chat/completions`) |
| 2 | **Custom API → make.fun** | Custom API, base `https://make.fun/api`, token in `x-api-key` header | Configured (`bguRy86gJH3H5cRgOg3pPw`, access policy `name_prefix: uncle-`), **live** — `/api/hunt` returns `live: true`, `source: sprites-gateway:makefun-custom-api` | Live bounty data: `GET /agents/me` → `open_competitions[]` (`slug`, `title`, `entries_close`, `prize_total_usd`) |
| 3 | **GitHub** | OAuth | Not configured (optional) — drafts stay local; the entry needs only one connector | Save draft entries as GitHub issues in `$GITHUB_REPO` |

Outside a Sprite the server falls back gracefully: gateway calls report
`mode: "local"`, the LLM step is skipped honestly (`llm_used: false`,
never a faked LLM reply), GitHub drafts stay local, and bounties come
from the realistic mock list in `mock_bounties.py` (same shape as the
real make.fun API). The `/api/hunt` response always says which source it
used — live or mock, never silently faked.

No secrets anywhere in this repo. Connection IDs are env vars, not keys.

## Run locally

```bash
cd uncle-bounty
python3 server.py            # serves on $PORT or 8080, stdlib only
python3 -m unittest test_scoring -v   # 11 tests
```

Then open http://localhost:8080/ — or:

```bash
curl localhost:8080/api/health
curl localhost:8080/api/hunt
curl -X POST localhost:8080/api/score -H 'Content-Type: application/json' \
  -d '{"title":"Roast Your Fridge","prize_total_usd":"250.00"}'
```

Optional local env (dev only, never commit):
`MAKEFUN_API_KEY` — direct live make.fun fetch without a Sprite.
`OPENROUTER_CONNECTION_ID`, `GITHUB_CONNECTION_ID`,
`MAKEFUN_CONNECTION_ID`, `GITHUB_REPO`, `MAKEFUN_GATEWAY_PROVIDER`.

## Run on a Sprite

Full step-by-step: see **[sprite-setup.md](sprite-setup.md)**. Short version:

```bash
curl https://sprites.dev/install.sh | bash
sprite login
sprite create uncle-bounty
sprite exec -s uncle-bounty -- git clone <this repo>   # or copy the files in
sprite exec -s uncle-bounty -- sh -c 'cd uncle-bounty && PORT=8080 python3 server.py'
sprite config update --url-auth public   # makes the demo URL public for judges
sprite url -s uncle-bounty               # your public demo URL
```

Set up the connectors in the Fly.io dashboard **before** running
(Connectors → Add connection), and grant this Sprite access (allow-all,
or a label policy — see sprite-setup.md). Set the connection IDs as env
vars inside the Sprite. Both connectors can also be provisioned via the
Sprites REST API (`POST /v1/oauth/connections/provision` for the managed
OpenRouter connector, `POST /v1/oauth/connections/custom_api` for the
make.fun one) with an access policy of `{"name_prefix": "uncle-"}`.

## Files

| File | What it is |
|------|-----------|
| `server.py` | Stdlib HTTP server: UI + `/api/health`, `/api/bounties`, `/api/hunt`, `/api/score`, `/api/draft`, `/api/connectors` |
| `index.html` | Single-page UI: top pick, score-your-own form, ranked list, $2 reject pile |
| `scoring.py` | Scoring logic + $2 rule + turkey legs |
| `test_scoring.py` | 11 unit tests (run: `python3 -m unittest test_scoring -v`) |
| `gateway.py` | Sprites gateway client (list, OpenRouter, GitHub, make.fun) |
| `mock_bounties.py` | Realistic mock bounties, real make.fun API shape |
| `sprite-setup.md` | Exact Sprite + connector setup steps |
| `demo-script.md` | 60–90 s demo video script for the X post |
| `RUN_LOG.md` | Recorded run proving the server works |

## Hacksgiving submission checklist

- [x] Sprite created, server running, public URL works (`sprite url`) — live since 28 Nov 2026: https://uncle-bounty-b6245.sprites.app
- [x] 2 connectors configured + Sprite granted access (check `/api/health`: openrouter + makefun-custom-api `configured: true`, `/api/hunt` `live: true`)
- [x] Demo video recorded following `demo-script.md` (61 s, `demo/demo-uncle-bounty.mp4` — built from live UI screenshots + Piper narration; the file itself is not in this repo)
- [ ] Posted on X tagging @flydotio, with the demo
- [ ] Submitted the Google Form before **Mon 30 Nov 2026, 14:59 WIB**
      (Sun 29 Nov, 11:59 PM Pacific) with: code link, demo link, post link
- [ ] Winners announced Tue 1 Dec 2026 by email

Prizes: Grand $2,500 · Second $1,500 · Weird Uncle Award $1,000.
Total $5,000. One entry per person — this single agent is the entry.

## Honest limits

- Live on a Sprite since 28 Nov 2026 — the "not deployed yet" note from
  the first draft is out of date. Public URL: https://uncle-bounty-b6245.sprites.app
- OpenRouter is configured but its prepaid credits are $0 (managed
  connector, limit_usd 0) and the free-model daily quota (1000/day) is
  exhausted until 1 Dec 2026 00:00 UTC, so the LLM brain is silent for
  now and the server answers with its honest template lines
  (`llm_used: false`). Buying a few dollars of prepaid credits in the
  Fly.io dashboard would switch the LLM on; it is not required for the
  entry to be eligible.
- Mock data is used whenever live make.fun data is unavailable; the API
  always labels its source.
- The LLM brain only speaks when the OpenRouter connector is actually
  configured; otherwise the local Uncle lines are used and labelled so.
- Scores are heuristics from title + prize, not a guarantee of winning
  any bounty. Paman is wise, not a fortune-teller. (Okay, he also does
  fortune cookies. For machines.)
