# Demo script — Uncle Bounty (60–90 seconds, for X)

Goal of the video: in 90 seconds a judge sees (1) it runs on a Sprite,
(2) it uses real Sprites connectors, (3) it is genuinely useful AND the
weirdest uncle at the table. Record the screen + talk over it, casual
and fast. Total target: ~75 seconds.

## 0–10 s — Hook (face to camera, or over the UI)

> "Ini Paman saya. Dia makan kalkun, dia berburu bounty, dan dia
> menolak semua bounty $2. Kenalin: Uncle Bounty."

Show the UI header: 🦃 Uncle Bounty, turkey-leg badges.

## 10–30 s — The hunt (the useful part)

- Open the public Sprite URL. Point at the mode badge: "jalan di
  Sprite".
- Show **Pilihan Paman hari ini** — the top pick with 🍗🍗🍗🍗·,
  score, prize, "tutup X hari lagi".
- Scroll the ranked list. Say one line: "Dia urutkan dari hadiah,
  usaha, dan seberapa aneh bounty-nya."

## 30–50 s — The $2 rejection (the weird + honest part)

- Type into "Nilai bounty sendiri": `The Funniest Sick-Day Excuse`,
  prize `2.00`. Hit "Tanya Paman".
- Show the result: `REJECTED_2USD`, score 0, and read Paman's line
  out loud: *"Dua dolar? Paman beli kerupuk aja masih mikir. SKIP."*
- Then score a real one, e.g. `Roast Your Fridge — $250` →
  RECOMMENDED, 3 turkey legs.

## 50–70 s — The connectors are real (the Sprite part)

- Terminal (inside the Sprite): run
  `curl -s https://api.sprites.dev/v1/gateway/list`
  and `curl -s localhost:8080/api/health` — point at `"mode": "sprite"`
  and the three connectors: OpenRouter, GitHub, make.fun Custom API.
- One line: "Kuncinya tidak ada di Sprite — semua lewat gateway."

## 70–85 s — Close

- Back to the UI, top pick on screen.
- "Satu agent: pemburu bounty yang nggak mau bounty $2, dan paman
  paling aneh di meja Thanksgiving. Uncle Bounty — Hacksgiving 2026."
- End card (text on screen): repo link + `fly.io/hacksgiving`.

## Checklist before recording

- [ ] Sprite server running, public URL opens without login
- [ ] `/api/hunt` shows live data if possible (mock is fine — say so
      on camera if it is mock, don't fake it)
- [ ] The $2 demo bounty typed correctly — it must show REJECTED_2USD
- [ ] Phone screen-recording on, mic on, quiet room
- [ ] Keep it under 90 seconds — cut the terminal part first if long

## Posting

Post the video on X, tag @flydotio, link the repo + the Sprite URL.
That post link goes into the Hacksgiving Google Form, together with
the code link and the demo link.
