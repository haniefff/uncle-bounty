"""Uncle Bounty — agent server. Stdlib only, no pip install needed.

Run:  python3 server.py          (serves on $PORT or 8080)
Test: curl localhost:8080/api/health
      curl localhost:8080/api/hunt

Endpoints:
  GET  /              the web UI (index.html)
  GET  /api/health    status, mode (sprite/local), connector config
  GET  /api/connectors  gateway list (Sprite) or local note
  GET  /api/bounties  live via Sprites gateway / direct key, else mock
  GET  /api/hunt      ranked recommendations, $2-filtered
  POST /api/score     {"title": ..., "prize_total_usd": ...} -> scored bounty
  POST /api/draft     {"slug","title","prize_total_usd"} -> GitHub issue draft
                       (or a local draft when GitHub is not wired up)
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from gateway import (connector_status, github_save_draft, in_sprite,
                     list_connectors, llm_via_openrouter, makefun_live)
from mock_bounties import MOCK_BOUNTIES
from scoring import hunt, score_bounty

HERE = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "8080"))

UNCLE_GREETING = (
    "Halo Nak, Paman sudah bangun dari sofa. "
    "Kasih Paman bounty, Paman kasih tau mana yang layak dikejar — "
    "dan mana yang cuma uang parkir."
)


def get_bounties() -> dict:
    """Live first, mock fallback. The 'source' field always says which."""
    live = makefun_live()
    if live.get("ok") and live.get("bounties"):
        return {"source": live["source"], "bounties": live["bounties"],
                "live": True}
    return {"source": "mock (live make.fun unavailable: "
                      + str(live.get("error", "no connector")) + ")",
            "bounties": list(MOCK_BOUNTIES), "live": False}


def draft_markdown(scored: dict) -> str:
    return (
        f"# Draft entry — {scored['title']}\n\n"
        f"- Bounty: `{scored.get('slug')}`\n"
        f"- Prize total: ${scored['prize_usd']:.2f}\n"
        f"- Uncle score: {scored['score']}/100 "
        f"({scored['turkey_display']} turkey legs)\n"
        f"- Verdict: {scored['verdict']}\n"
        f"- Weirdness: {scored['weirdness']}/5, effort: "
        f"{scored['effort_1_to_5']}/5\n\n"
        f"> {scored['uncle_says']}\n\n"
        f"Reason: {scored['reason']}\n\n"
        f"<!-- Drafted by Uncle Bounty on a Fly.io Sprite. "
        f"Fill in the real entry below before submitting. -->\n"
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep stdout clean
        pass

    def _send(self, status: int, payload, content_type="application/json"):
        if isinstance(payload, (dict, list)):
            body = json.dumps(payload, indent=2).encode()
        elif isinstance(payload, str):
            body = payload.encode()
        else:
            body = payload
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (json.JSONDecodeError, ValueError):
            return {}

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/health":
            self._send(200, {
                "status": "ok",
                "agent": "uncle-bounty",
                "mode": "sprite" if in_sprite() else "local",
                "in_sprite": in_sprite(),
                "uncle_says": UNCLE_GREETING,
                "connectors": connector_status(),
                "rules": {"min_prize_usd": 2.00,
                          "note": "Bounties totalling $2.00 or less are rejected, never recommended."},
            })
        elif self.path == "/api/connectors":
            self._send(200, list_connectors())
        elif self.path == "/api/bounties":
            data = get_bounties()
            self._send(200, {"source": data["source"], "live": data["live"],
                             "count": len(data["bounties"]),
                             "bounties": data["bounties"]})
        elif self.path == "/api/hunt":
            data = get_bounties()
            result = hunt(data["bounties"])
            result["source"] = data["source"]
            result["live"] = data["live"]
            self._send(200, result)
        else:
            self._send(404, {"error": "not found", "path": self.path})

    def do_POST(self):
        body = self._read_json()
        if self.path == "/api/score":
            if not body.get("title") and not body.get("slug"):
                self._send(400, {"error": "send {\"title\": ..., \"prize_total_usd\": ...}"})
                return
            scored = score_bounty(body)
            # Ask the brain for a one-liner only if the connector exists;
            # otherwise the local uncle line in `scored` stands on its own.
            if scored["verdict"] == "RECOMMENDED":
                llm = llm_via_openrouter(
                    f"Bounty '{scored['title']}' worth ${scored['prize_usd']:.2f}, "
                    f"score {scored['score']}/100. One funny sentence: chase it or not?")
                scored["llm_comment"] = llm.get("text")
                scored["llm_used"] = bool(llm.get("llm"))
            self._send(200, scored)
        elif self.path == "/api/draft":
            if not body.get("title") and not body.get("slug"):
                self._send(400, {"error": "send a bounty with title/slug to draft"})
                return
            scored = score_bounty(body)
            if scored["verdict"] == "REJECTED_2USD":
                self._send(200, {"saved": False, "scored": scored,
                                 "error": "Paman refuses to draft a $2 bounty. "
                                          "No draft saved, on purpose."})
                return
            md = draft_markdown(scored)
            gh = github_save_draft(f"Draft entry: {scored['title']}", md)
            self._send(200, {"saved": bool(gh.get("saved")), "scored": scored,
                             "github": gh, "draft_markdown": md})
        else:
            self._send(404, {"error": "not found", "path": self.path})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"Uncle Bounty listening on :{PORT} "
          f"(mode={'sprite' if in_sprite() else 'local'}) — {UNCLE_GREETING}")
    server.serve_forever()
