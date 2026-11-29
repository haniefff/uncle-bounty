"""Uncle Bounty — scoring logic.

Pure functions, no network, no secrets. Fully unit-tested in
test_scoring.py.

The one hard rule (from the human, 26 Nov 2026, and baked into this
agent): a bounty whose TOTAL prize is $2.00 or less is NEVER
recommended. Not "low priority" — rejected outright, score 0.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone

MIN_PRIZE_USD = 2.00  # hard floor: <= this is rejected, never recommended

# Words that make Uncle's weirdness radar beep. Deterministic on purpose:
# judges can re-run the same title and get the same turkey legs.
WEIRD_WORDS = {
    "fridge": 2, "robot": 1, "turkey": 2, "thanksgiving": 2,
    "ghost": 2, "haunted": 2, "toilet": 2, "sick": 1, "excuse": 1,
    "autocorrect": 1, "fridge": 2, "fortune": 1, "cookie": 1,
    "villain": 1, "dark lord": 2, "necromancer": 2, "unplugging": 1,
    "last words": 1, "epitaph": 2, "monday": 1, "meeting": 1,
    "passive-aggressive": 2, "roast": 1, "weird": 2, "strange": 2,
    "absurd": 2, "elevator": 1, "secret logbook": 1, "battery": 1,
    "charger": 1, "dog ate": 2, "homework": 1, "one line": 1,
    "one-line": 1, "two robots": 2, "squid": 1, "pickle": 2,
}

# Rough effort guess from the title alone (1 = a one-liner, 5 = build a game).
EFFORT_WORDS = {
    "game": 5, "site": 4, "website": 4, "app": 4, "video": 3,
    "poster": 2, "image": 2, "song": 3, "story": 2, "pitch": 1,
    "joke": 1, "one-line": 1, "one line": 1, "pickup": 1,
    "fortune": 1, "excuse": 1, "text": 1, "reply": 1, "solver": 5,
    "forecast": 4, "simulator": 5, "dashboard": 4,
}

UNCLE_REJECTS = [
    "Paman bilang TIDAK. $2 itu bukan bounty, itu uang parkir.",
    "Dua dolar? Paman beli kerupuk aja masih mikir. SKIP.",
    "Nak, Paman sudah makan 3 piring kalkun demi kamu. Jangan buang waktu buat $2.",
]
UNCLE_LOVES = [
    "INI DIA. Paman angkat topi kalkun untuk bounty ini.",
    "Paman rela bangun dari sofa demi yang ini.",
    "Ambil ini, Nak. Paman sudah cium bau duitnya dari dapur.",
]


def _stable_pick(text: str, n: int) -> int:
    """Stable pick (hash() is randomised per process — never use it here)."""
    return sum(text.encode("utf-8")) % n


def parse_prize(value) -> float:
    """Prize may arrive as '250.00', 250, '$250' or None. Never crash."""
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace("$", "").replace(",", "")
    try:
        return float(text)
    except ValueError:
        return 0.0


def is_rejected_2usd(prize_usd: float) -> bool:
    """The hard rule: total prize <= $2.00 is rejected, always."""
    return parse_prize(prize_usd) <= MIN_PRIZE_USD


def weirdness(title: str) -> int:
    """0-5 weirdness score from the title. Deterministic."""
    low = (title or "").lower()
    points = 0
    for word, pts in WEIRD_WORDS.items():
        if word in low:
            points += pts
    points += low.count("!")  # shouting is weird. Paman respects shouting.
    points += 1 if "?" in low else 0
    return max(0, min(5, points))


def effort(title: str) -> int:
    """1-5 rough effort guess from the title. 3 = unknown/medium."""
    low = (title or "").lower()
    best = 0
    for word, level in EFFORT_WORDS.items():
        if word in low:
            best = max(best, level)
    return best or 3


def turkey_legs(score: float) -> int:
    """0-5 turkey legs from a 0-100 score. 🍗🍗🍗🍗🍗"""
    if score <= 0:
        return 0
    return max(1, min(5, math.ceil(score / 20)))


def days_left(entries_close) -> int | None:
    """Whole days until entries close, or None if unknown/past-parse fails."""
    if not entries_close:
        return None
    try:
        text = str(entries_close).replace("Z", "+00:00")
        close = datetime.fromisoformat(text)
        if close.tzinfo is None:
            close = close.replace(tzinfo=timezone.utc)
        delta = close - datetime.now(timezone.utc)
        return max(0, math.ceil(delta.total_seconds() / 86400))
    except ValueError:
        return None


def score_bounty(bounty: dict) -> dict:
    """Score one bounty. Returns a JSON-able dict, always.

    Scoring (0-100, before the $2 guillotine):
      prize component  up to 60 pts (log scale, $500 ~= full marks)
      weirdness bonus  up to 20 pts (weird wins the Weird Uncle Award)
      effort penalty   up to -20 pts (a $500 game is not a $500 one-liner)
      urgency bonus    up to 10 pts (closing in <= 2 days)
    """
    title = str(bounty.get("title") or bounty.get("slug") or "Untitled bounty")
    prize = parse_prize(
        bounty.get("prize_total_usd", bounty.get("prize_usd", bounty.get("prize")))
    )
    weird = weirdness(title)
    eff = effort(title)
    left = days_left(bounty.get("entries_close"))

    if is_rejected_2usd(prize):
        return {
            "slug": bounty.get("slug"),
            "title": title,
            "prize_usd": prize,
            "verdict": "REJECTED_2USD",
            "score": 0,
            "turkey_legs": 0,
            "turkey_display": "—",
            "weirdness": weird,
            "effort_1_to_5": eff,
            "days_left": left,
            "entries_close": bounty.get("entries_close"),
            "uncle_says": UNCLE_REJECTS[_stable_pick(title, len(UNCLE_REJECTS))],
            "reason": f"Total prize ${prize:.2f} is $2.00 or less — hard rule, never recommended.",
        }

    prize_pts = 60 * min(1.0, math.log10(prize + 1) / math.log10(501))
    weird_pts = weird * 4
    effort_pts = -(eff - 1) * 5
    urgency_pts = 10 if left is not None and left <= 2 else (5 if left is not None and left <= 5 else 0)
    score = max(1, min(100, round(prize_pts + weird_pts + effort_pts + urgency_pts)))
    legs = turkey_legs(score)
    verdict = "RECOMMENDED" if score >= 55 else ("MAYBE" if score >= 35 else "SKIP")
    uncle = UNCLE_LOVES[_stable_pick(title, len(UNCLE_LOVES))] if verdict == "RECOMMENDED" else (
        "Lumayan, Nak. Paman simpan di piring kedua." if verdict == "MAYBE"
        else "Paman lihat piringnya kosong. Lewati saja."
    )
    return {
        "slug": bounty.get("slug"),
        "title": title,
        "prize_usd": prize,
        "verdict": verdict,
        "score": score,
        "turkey_legs": legs,
        "turkey_display": "🍗" * legs + "·" * (5 - legs),
        "weirdness": weird,
        "effort_1_to_5": eff,
        "days_left": left,
        "entries_close": bounty.get("entries_close"),
        "uncle_says": uncle,
        "reason": (
            f"${prize:.2f} total, weirdness {weird}/5, effort {eff}/5"
            + (f", closes in {left}d" if left is not None else "")
            + "."
        ),
    }


def hunt(bounties: list[dict]) -> dict:
    """Rank bounties: recommended first, $2 ones listed as rejected."""
    scored = [score_bounty(b) for b in (bounties or [])]
    good = sorted(
        [s for s in scored if s["verdict"] != "REJECTED_2USD"],
        key=lambda s: (-s["score"], -s["prize_usd"]),
    )
    rejected = [s for s in scored if s["verdict"] == "REJECTED_2USD"]
    return {
        "recommended": good,
        "rejected_2usd": rejected,
        "counts": {
            "total": len(scored),
            "recommended_or_maybe": len(good),
            "rejected_2usd": len(rejected),
        },
        "top_pick": good[0] if good else None,
    }
