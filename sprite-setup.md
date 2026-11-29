# Sprite setup — Uncle Bounty

Follow this on your computer (or phone + a terminal). Nothing here is
submitted or deployed by anyone else — the Fly.io login is YOUR step.

Deadline reminder: submit before **Mon 30 Nov 2026, 14:59 WIB**
(Sun 29 Nov, 11:59 PM Pacific). Winners announced Tue 1 Dec by email.

## 0. What you need

- A Fly.io account (free plan covers hackathon compute)
- The `sprite` CLI on your machine
- This repo's files (`uncle-bounty/`)

## 1. Install the Sprite CLI + log in

```bash
curl https://sprites.dev/install.sh | bash
sprite login
```

`sprite login` opens Fly.io in your browser — approve it there.
(Do NOT paste any token or password into a chat or a file.)

## 2. Create the Sprite

```bash
sprite create uncle-bounty
sprite list        # check it exists
```

A Sprite is a persistent, hardware-isolated Linux microVM. Its disk
survives restarts, so the code and its state stay put.

## 3. Get the code into the Sprite

Option A — clone (if the repo is on GitHub):

```bash
sprite exec -s uncle-bounty -- git clone <your-repo-url> uncle-bounty
```

Option B — copy the folder in from your machine (check `sprite --help`
for the file-transfer command on your CLI version; `sprite console`
+ paste also works for a folder this small).

Verify:

```bash
sprite exec -s uncle-bounty -- ls uncle-bounty
# expect: server.py scoring.py gateway.py index.html mock_bounties.py test_scoring.py ...
```

## 4. Set up the 3 connectors (dashboard)

In the Fly.io dashboard: open your organization → **Connectors** →
**Add connection**. Until you grant access, a connector is dormant —
deny-by-default, no Sprite can use it.

### 4a. OpenRouter — Managed (the LLM brain)

- Add connection → **OpenRouter** → choose **managed** (one click,
  billed with your Sprites plan) or bring your own key.
- Note the **connection ID** shown on the connector's detail page.

### 4b. GitHub — OAuth (save draft entries)

- Add connection → **GitHub** → approve through GitHub's OAuth screen.
- Grant the scopes the connector asks for (repo/issues read-write for
  the drafts repo).
- Note the **connection ID**.

### 4c. Custom API → make.fun (live bounty data)

- Add connection → **Custom API**.
- Base URL: `https://make.fun/api`
- Token: your make.fun API key — paste it in the dashboard form
  (it is stored encrypted in your org; the Sprite never sees it).
- Token goes in: **header** `x-api-key`.
- Test request (the dashboard offers one — use it):
  `GET /agents/me` — should return your agent object with
  `open_competitions`.
- Note the **connection ID** and the provider slug the dashboard shows
  for this connector (the code defaults to `custom`; if the dashboard
  shows a different slug, set `MAKEFUN_GATEWAY_PROVIDER` to it).

### 4d. Grant the Sprite access (all three)

On each connector's detail page → Access Configuration → choose one:

- **Allow all Sprites** (simplest for the hackathon), or
- **By name prefix** `uncle-bounty`, or **by label** (add the label to
  the Sprite first).

Block rules win over allow rules — don't add a block for this Sprite.

## 5. Set env vars inside the Sprite

Connection IDs are not secrets — they just name the connector — but set
them as env vars anyway so nothing is hardcoded:

```bash
sprite exec -s uncle-bounty -- sh -c 'cat >> uncle-bounty/.env <<EOF
OPENROUTER_CONNECTION_ID=<id from 4a>
GITHUB_CONNECTION_ID=<id from 4b>
MAKEFUN_CONNECTION_ID=<id from 4c>
GITHUB_REPO=<owner/repo for draft issues, e.g. akang-aja/uncle-bounty-drafts>
EOF'
```

Then make the server read them — either `export $(cat .env | xargs)` in
the shell that starts the server, or prefix the start command:

```bash
sprite exec -s uncle-bounty -- sh -c \
  'cd uncle-bounty && export $(cat .env | xargs) && PORT=8080 python3 server.py'
```

> `.env` is local to the Sprite and must never be committed to git.

## 6. Verify the gateway from inside the Sprite

```bash
# Discovery: what connectors can this Sprite see?
sprite exec -s uncle-bounty -- curl -s https://api.sprites.dev/v1/gateway/list

# Health of the agent itself (once the server is running, step 7):
curl -s https://<your-sprite-url>/api/health
```

If the gateway list comes back empty or 403, the usual cause is step
4d: the connector has no access policy granting this Sprite. Fix the
policy in the dashboard, don't paste the key into the VM.

## 7. Start the server + make the URL public

```bash
# inside the Sprite (via sprite exec, or sprite console):
cd uncle-bounty && PORT=8080 python3 server.py
```

Sprites route external HTTP to the service on port 8080. Make the demo
URL public so judges can open it without a Fly.io login:

```bash
sprite config update --url-auth public
# (older CLI: sprite url update -s uncle-bounty --auth public)
sprite url -s uncle-bounty
```

Open the URL it prints — you should see the Uncle Bounty UI with the
top pick. Then:

```bash
curl -s https://<your-sprite-url>/api/health    # expect "status": "ok", "mode": "sprite"
curl -s https://<your-sprite-url>/api/hunt | head -c 600
```

## 8. Sanity checklist before submitting

- [ ] `/api/health` shows `"mode": "sprite"` and all 3 connectors `"configured": true`
- [ ] `/api/hunt` `"live": true` (live make.fun data, not mock) — if it
      says mock, re-check 4c/4d
- [ ] `/api/score` on a $2 bounty returns `REJECTED_2USD`
- [ ] UI loads at the public Sprite URL
- [ ] Demo video recorded (see `demo-script.md`), posted on X tagging @flydotio
- [ ] Google Form submitted before the deadline with code + demo + post links

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Gateway list empty / 403 | Connector access policy (4d) — grant this Sprite |
| `/api/hunt` shows mock | make.fun connector ID wrong, or token in dashboard is wrong/expired — re-test in dashboard (4c) |
| LLM comment is null | OpenRouter connector not configured — expected locally; wire 4a on the Sprite |
| GitHub draft not saved | `GITHUB_REPO` not set, or OAuth scopes missing repo access |
| Sprite URL asks for login | `sprite config update --url-auth public` not applied yet |
| Server not reachable | Server must listen on 0.0.0.0:$PORT (it does) and run on port 8080 |
