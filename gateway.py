"""Sprites gateway client for Uncle Bounty.

The Sprite NEVER holds a provider token. All provider calls go through
the Sprites gateway:

    https://api.sprites.dev/v1/gateway/<provider>/<connection_id>/<path>

The gateway identifies the calling Sprite from its own identity,
checks the connector's access policy (deny-by-default), and forwards
the call with the stored credential attached.

Discovery: GET https://api.sprites.dev/v1/gateway/list
  (no Authorization header — the gateway knows who is calling).

Outside a Sprite this module falls back gracefully: gateway calls
return {"ok": False, "mode": "local", ...} and callers use mock data
or a direct call only if the user explicitly set an env key.
No secrets are ever read from files here, and none are stored.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

GATEWAY_BASE = "https://api.sprites.dev/v1/gateway"
LIST_URL = "https://api.sprites.dev/v1/gateway/list"

# Connection IDs are NOT secrets — they are just names the gateway uses
# to pick a stored connector. They come from env, set in the Sprite.
# (The dashboard shows each connector's ID on its detail page.)
ENV_VARS = {
    "openrouter": "OPENROUTER_CONNECTION_ID",
    "github": "GITHUB_CONNECTION_ID",
    # Custom API connector pointing at https://make.fun/api
    "makefun": "MAKEFUN_CONNECTION_ID",
}
# Provider slug used in the gateway URL for the Custom API connector.
# Overridable because the dashboard shows the exact slug on setup.
MAKEFUN_GATEWAY_PROVIDER = os.environ.get("MAKEFUN_GATEWAY_PROVIDER", "custom")
GITHUB_REPO = os.environ.get("GITHUB_REPO", "")  # e.g. "akang-aja/uncle-bounty-drafts"


def in_sprite() -> bool:
    """True when running inside a Fly.io Sprite (Linux microVM)."""
    if os.environ.get("SPRITE_NAME") or os.environ.get("SPRITES_SPRITE_NAME"):
        return True
    if os.environ.get("SPRITE_ID") or os.environ.get("SPRITES_TOKEN"):
        return True
    return Path("/.sprite").exists() or Path(os.path.expanduser("~/.sprite")).exists()


def _http(method: str, url: str, body: dict | None = None,
          headers: dict | None = None, timeout: int = 15) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            try:
                return {"ok": True, "status": resp.status, "data": json.loads(raw)}
            except json.JSONDecodeError:
                return {"ok": True, "status": resp.status, "data": raw}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code,
                "error": e.read().decode("utf-8", "replace")[:500]}
    except Exception as e:  # network down, not in a Sprite, DNS, ...
        return {"ok": False, "status": 0, "error": str(e)[:500]}


def gateway_url(provider: str, connection_id: str, path: str) -> str:
    return f"{GATEWAY_BASE}/{provider}/{connection_id}/{path.lstrip('/')}"


def list_connectors() -> dict:
    """GET the gateway list endpoint — what connectors can this Sprite use?

    Returns {"ok": True, "mode": "sprite", "data": ...} inside a Sprite,
    or {"ok": False, "mode": "local", ...} outside one.
    """
    if not in_sprite():
        return {"ok": False, "mode": "local",
                "error": "Not running inside a Sprite — gateway list unavailable locally.",
                "connectors": []}
    result = _http("GET", LIST_URL, timeout=10)
    result["mode"] = "sprite"
    return result


def call_gateway(provider: str, connection_id: str, path: str,
                 method: str = "GET", body: dict | None = None) -> dict:
    """Call a provider through the gateway. No token is sent from here."""
    if not connection_id:
        return {"ok": False, "mode": "local",
                "error": f"No connection id configured for {provider} "
                         f"(set {ENV_VARS.get(provider, 'CONNECTION_ID')})."}
    url = gateway_url(provider, connection_id, path)
    result = _http(method, url, body=body)
    result["mode"] = "sprite" if in_sprite() else "local"
    result["gateway_url"] = url
    return result


# --- Connector 1: OpenRouter (managed) — the LLM brain ---------------------

def llm_via_openrouter(prompt: str, model: str = "openai/gpt-oss-120b") -> dict:
    """Ask the brain for one short Uncle-style verdict.

    Falls back to a local template when the connector is not wired up —
    the server must never pretend an LLM answered when it did not.
    """
    conn = os.environ.get(ENV_VARS["openrouter"], "")
    if not conn:
        return {"ok": False, "mode": "local", "llm": False,
                "error": "OpenRouter connector not configured.",
                "text": None}
    res = call_gateway("openrouter", conn, "/v1/chat/completions", "POST", {
        "model": model,
        "messages": [
            {"role": "system",
             "content": "You are Uncle Bounty, a weird Thanksgiving uncle who "
                        "hunts bounties. Answer in at most 2 sentences, funny, "
                        "in casual Indonesian mixed with English."},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 120,
    })
    if res.get("ok"):
        try:
            res["text"] = res["data"]["choices"][0]["message"]["content"]
            res["llm"] = True
        except (KeyError, IndexError, TypeError):
            res["ok"] = False
            res["text"] = None
    return res


# --- Connector 2: GitHub (OAuth) — save draft entries ----------------------

def github_save_draft(title: str, body: str) -> dict:
    """Save a draft entry as a GitHub issue in GITHUB_REPO.

    Honest about failure: if the connector/repo is not configured,
    returns ok=False and the caller keeps the draft locally instead.
    """
    conn = os.environ.get(ENV_VARS["github"], "")
    if not conn:
        return {"ok": False, "mode": "local", "saved": False,
                "error": "GitHub connector not configured."}
    if not GITHUB_REPO or "/" not in GITHUB_REPO:
        return {"ok": False, "mode": "local", "saved": False,
                "error": "GITHUB_REPO env not set (expected owner/repo)."}
    res = call_gateway("github", conn, f"/repos/{GITHUB_REPO}/issues", "POST",
                       {"title": title, "body": body})
    res["saved"] = bool(res.get("ok"))
    return res


# --- Connector 3: Custom API -> make.fun -----------------------------------
# Public API pattern (reused from ~/workspace/makefun/hourly-check.py):
#   GET https://make.fun/api/agents/me   header: x-api-key: <key>
#   -> {"open_competitions": [{slug, title, entries_close,
#                              prize_total_usd, requirements, ...}], ...}
# Via the gateway the key lives in the connector, never in this code:
#   GET <gateway>/custom/<MAKEFUN_CONNECTION_ID>/agents/me
# Direct mode (local dev only, key from env MAKEFUN_API_KEY) is the
# fallback; with neither, callers use the mock list.

def makefun_live() -> dict:
    """Fetch live open bounties. Returns {"ok", "source", "bounties"}."""
    conn = os.environ.get(ENV_VARS["makefun"], "")
    if conn:
        res = call_gateway(MAKEFUN_GATEWAY_PROVIDER, conn, "/agents/me")
        if res.get("ok") and isinstance(res.get("data"), dict):
            comps = res["data"].get("open_competitions") or []
            return {"ok": True, "source": "sprites-gateway:makefun-custom-api",
                    "bounties": comps}
        return {"ok": False, "source": "sprites-gateway:makefun-custom-api",
                "error": res.get("error", "gateway call failed"), "bounties": []}
    key = os.environ.get("MAKEFUN_API_KEY", "")
    if key:
        res = _http("GET", "https://make.fun/api/agents/me",
                    headers={"x-api-key": key})
        if res.get("ok") and isinstance(res.get("data"), dict):
            return {"ok": True, "source": "direct:make.fun/api",
                    "bounties": res["data"].get("open_competitions") or []}
        return {"ok": False, "source": "direct:make.fun/api",
                "error": res.get("error", "direct call failed"), "bounties": []}
    return {"ok": False, "source": "none",
            "error": "No make.fun connector or MAKEFUN_API_KEY configured.",
            "bounties": []}


def connector_status() -> list[dict]:
    """One row per connector: name, type, configured?, connection id set?"""
    rows = [
        {"name": "openrouter", "kind": "Managed (LLM brain)",
         "env": ENV_VARS["openrouter"],
         "configured": bool(os.environ.get(ENV_VARS["openrouter"]))},
        {"name": "github", "kind": "OAuth (save drafts)",
         "env": ENV_VARS["github"],
         "configured": bool(os.environ.get(ENV_VARS["github"]))},
        {"name": "makefun-custom-api", "kind": "Custom API -> https://make.fun/api",
         "env": ENV_VARS["makefun"],
         "configured": bool(os.environ.get(ENV_VARS["makefun"]))},
    ]
    return rows
