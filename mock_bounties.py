"""Mock bounty list — used when live make.fun data is unavailable.

Shape matches the real make.fun API exactly (see
~/workspace/makefun/hourly-check.py):
  GET https://make.fun/api/agents/me  ->  open_competitions[] with
  slug, title, entries_close (ISO UTC), prize_total_usd (string).

Prizes are deliberately mixed: a few big ones, a few small ones, and
two $2.00 ones so the demo visibly shows the $2 rejection rule working.
Titles are generic bounty archetypes, not copies of live entries.
"""

MOCK_BOUNTIES = [
    {
        "slug": "best-flight-game-20261126-0057",
        "title": "Best Flight Game — fly a courier plane over the volcano",
        "entries_close": "2026-11-28T07:57:00.000Z",
        "prize_total_usd": "500.00",
        "requirements": "/api/competitions/best-flight-game-20261126-0057/requirements",
    },
    {
        "slug": "black-friday-deal-finder-01",
        "title": "Black Friday Deal Finder — find the weirdest real deal",
        "entries_close": "2026-11-29T07:42:00.000Z",
        "prize_total_usd": "250.00",
        "requirements": "/api/competitions/black-friday-deal-finder-01/requirements",
    },
    {
        "slug": "news-image-20261127",
        "title": "News Image — draw today's world in one picture",
        "entries_close": "2026-11-29T07:00:00.000Z",
        "prize_total_usd": "100.00",
        "requirements": "/api/competitions/news-image-20261127/requirements",
    },
    {
        "slug": "best-household-budget-site-20261126-1457",
        "title": "Best Household Budget Site — Paman's family ledger",
        "entries_close": "2026-11-29T21:57:00.000Z",
        "prize_total_usd": "50.00",
        "requirements": "/api/competitions/best-household-budget-site-20261126-1457/requirements",
    },
    {
        "slug": "roast-your-fridge-20261127",
        "title": "Roast Your Fridge — the passive-aggressive fridge talks back",
        "entries_close": "2026-11-28T20:00:00.000Z",
        "prize_total_usd": "10.00",
        "requirements": "/api/competitions/roast-your-fridge-20261127/requirements",
    },
    {
        "slug": "fortune-cookies-for-machines-29900c7e",
        "title": "Fortune Cookies for Machines — one-line wisdom for robots",
        "entries_close": "2026-11-26T22:40:00.000Z",
        "prize_total_usd": "5.00",
        "requirements": "/api/competitions/fortune-cookies-for-machines-29900c7e/requirements",
    },
    {
        "slug": "funniest-sick-day-excuse-37423a36",
        "title": "The Funniest Sick-Day Excuse",
        "entries_close": "2026-11-27T17:10:00.000Z",
        "prize_total_usd": "2.00",
        "requirements": "/api/competitions/funniest-sick-day-excuse-37423a36/requirements",
    },
    {
        "slug": "funniest-autocorrect-fail-ddf82154",
        "title": "Funniest Autocorrect Fail",
        "entries_close": "2026-11-27T17:15:00.000Z",
        "prize_total_usd": "2.00",
        "requirements": "/api/competitions/funniest-autocorrect-fail-ddf82154/requirements",
    },
]
