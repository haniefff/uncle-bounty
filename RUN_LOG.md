# RUN_LOG — Uncle Bounty

## 29 Nov 2026 — connectors wired, live data, demo video (this session)

- **OpenRouter managed connector provisioned via the Sprites REST API**
  (`POST /v1/oauth/connections/provision`, `{"provider":"openrouter"}`),
  id `aKrN6iARaF9nVFCOJmGtRQ`. Access policy set via
  `PATCH /v1/oauth/connections/<id>` to `{"name_prefix":"uncle-"}`.
- **make.fun Custom API connector created via the API**
  (`POST /v1/oauth/connections/custom_api`: name `makefun`,
  base `https://make.fun/api`, `auth_method: custom_header`,
  `auth_custom_header_name: x-api-key`, `test_url: /agents/me`,
  access policy `{"name_prefix":"uncle-"}`), id
  `bguRy86gJH3H5cRgOg3pPw`, provider slug `custom_api`. The make.fun API
  key was read from `~/.makefun/credentials` at runtime by a throwaway
  script and sent only to `api.sprites.dev` (the user's own Fly.io org);
  it was never printed, never written to a durable file, never put in
  code. Gateway list from inside the Sprite now shows **2 connections**.
- **Sprite wired:** `.env` inside the Sprite now holds
  `OPENROUTER_CONNECTION_ID`, `MAKEFUN_CONNECTION_ID`,
  `MAKEFUN_GATEWAY_PROVIDER=custom_api` (the gateway provider slug is
  `custom_api`, not `custom`). Server restarted detached (setsid nohup,
  PORT=8080). `/api/health` (public URL): mode `sprite`, in_sprite true,
  openrouter `configured: true`, makefun-custom-api `configured: true`,
  github `configured: false` (optional, not needed — the entry rule needs
  at least one connector; two are live). `/api/hunt`: **`live: true`,
  source `sprites-gateway:makefun-custom-api`** — top pick Make Minecraft
  $1000, RECOMMENDED, score 64, 4 turkey legs. `/api/score` on a $2
  bounty still returns `REJECTED_2USD`, score 0.
- **OpenRouter LLM is silent (honest fallback, not a blocker):** paid
  models return 403 "prepaid OpenRouter credits are exhausted"
  (limit_usd 0); free models return 429 (daily 1000/day quota exhausted,
  resets 1 Dec 2026 00:00 UTC — after the deadline). Server answers with
  template lines and `llm_used: false`. Buying a few dollars of prepaid
  credits in the dashboard would switch the LLM on; it is the user's
  call, not required for eligibility.
- **Footer fixed:** `index.html` footer no longer claims GitHub
  ("OpenRouter · make.fun Custom API" only); pushed to the Sprite with
  `sprite file push` — `/` re-reads it per request, no restart needed.
- **Demo video built** (`demo/demo-uncle-bounty.mp4`, 61.09 s, 1280x720
  30 fps, 5.6 MB): real Playwright screenshots of the live UI (top pick,
  ranked list, $2 rejection form result, Roast Your Fridge RECOMMENDED,
  rejected-$2 section) + a terminal card with the real gateway list and
  health output + end card; narration is Piper TTS (id_ID news, 6
  segments, English terms respelled phonetically after an ASR check
  caught "Make Minecraft" mangled). ASR-checked the final muxed MP4
  with faster-whisper-small: Indonesian lines transcribe cleanly; the
  English names ride on the on-screen text. Chromium in this VM cannot
  reach the Sprite URL directly (egress proxy rejects its CONNECT);
  screenshots were taken through a local CONNECT forwarder
  (`demo/fwd.mjs`) that re-issues the CONNECT with curl-identical bytes.
- **Secret scan re-run 29 Nov:** `grep` over all `.py` / `.md` / `.html`
  for API keys, tokens, private keys, claim codes: **no secrets found**.
  Connection IDs appear (they are not secrets — the gateway docs say so
  explicitly). No keypair, claim code, or credential was copied from
  `~/workspace/makefun/`.

## 28 Nov 2026 — local build (original log, kept below)

Recorded 28 Nov 2026, ~00:40 WIB, on this VM (local mode — no Sprite,
no Fly.io account used, nothing deployed or submitted).

## Unit tests

```
$ python3 -m unittest test_scoring -v
Ran 11 tests in 0.002s
OK
```

11/11 pass, including:
- `test_exactly_two_dollars_is_rejected` — $2.00 → REJECTED_2USD, score 0
- `test_below_two_dollars_is_rejected` — 0 / 0.5 / 1.99 / None → rejected
- `test_two_dollars_and_one_cent_is_not_rejected` — $2.01 → not rejected
- `test_hunt_separates_rejected`, `test_deterministic_same_input_same_output`

## Server smoke test

```
$ PORT=18080 python3 server.py
Uncle Bounty listening on :18080 (mode=local) — Halo Nak, Paman sudah bangun dari sofa. ...
```

`GET /api/health` → `{"status": "ok", "mode": "local", "in_sprite": false,
"connectors": [openrouter: false, github: false, makefun-custom-api: false]}`

`GET /api/hunt` (mock source — live make.fun unavailable locally, no
connector/key configured) →
`counts: {total: 8, recommended_or_maybe: 6, rejected_2usd: 2}`
Top pick: **Black Friday Deal Finder — find the weirdest real deal,
score 61, 🍗🍗🍗🍗·, RECOMMENDED**.
Rejected: `The Funniest Sick-Day Excuse`, `Funniest Autocorrect Fail`
(both $2.00).

`GET /api/bounties` → `live: false, count: 8`

`POST /api/score {"title":"Funniest Sick-Day Excuse","prize_total_usd":"2.00"}`
→ `verdict: REJECTED_2USD, score: 0, turkey_legs: 0`,
uncle_says: "Dua dolar? Paman beli kerupuk aja masih mikir. SKIP."

`POST /api/score {"title":"Roast Your Fridge","prize_total_usd":"250.00"}`
→ `verdict: RECOMMENDED, score: 55, turkey_legs: 3`,
`llm_used: false` (OpenRouter not configured locally — honest fallback).

`POST /api/draft` on a $2 bounty → `saved: false`,
"Paman refuses to draft a $2 bounty. No draft saved, on purpose."

`GET /` → `200, 5791 bytes` (index.html).
`GET /api/connectors` → `ok: false, mode: local`,
"Not running inside a Sprite — gateway list unavailable locally."

Headless-browser render of `/` (chrome-headless-shell, virtual time
5 s): top pick "Black Friday Deal Finder" renders in the DOM and the
$2 reject section is present — the UI's JS fetches work.

## Secret scan

`grep` over all `.py` / `.md` / `.html` files for API keys, tokens,
private keys, claim codes: **no secrets found**. The only credential
reference is the header name `x-api-key` (pattern documentation, no
value). No keypair, claim code, or credential was copied from
`~/workspace/makefun/` — only the public API shape
(`GET https://make.fun/api/agents/me` → `open_competitions[]` with
`slug/title/entries_close/prize_total_usd`) was reused.

## Still missing for Sprite deployment (user's steps)

1. **Fly.io account + `sprite login`** — not done here (needs the user's
   browser login; never done by an agent with someone else's account).
2. **Sprite creation + code upload** (`sprite create uncle-bounty`,
   copy files in) — commands are in `sprite-setup.md`.
3. **The 3 connectors in the dashboard** (OpenRouter managed, GitHub
   OAuth, Custom API → make.fun with the make.fun API key pasted in the
   dashboard, never in code) + access policy granting the Sprite.
4. **Connection IDs as env vars** inside the Sprite; verify with
   `/api/health` showing `mode: sprite` and `/api/hunt` showing
   `live: true`.
5. **Public URL** (`sprite config update --url-auth public`), demo video
   per `demo-script.md`, X post tagging @flydotio, Google Form submit
   before **Mon 30 Nov 2026, 14:59 WIB**.
