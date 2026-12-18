---
name: passport-news-daily
description: Make today's cards for the poster-news AI Passport firmware - ask the user's preferences, research and summarize stock, finance, tech, policy and economy news, build a validated pack, and after approval write it to the device over USB-C. Use when the user asks, in any language, to make or refresh today's news cards; not for firmware changes.
---

<p align="right"><a href="SKILL.zh_CN.md">简体中文</a> · <strong>English</strong></p>

# Daily News Cards for AI Passport

Run from the checkout of the news-card firmware branch (`git rev-parse --show-toplevel`).
The device shows the pack stored in its `news` partition and falls back to the 20
built-in cards when that partition is empty or invalid.

## 1. Preferences

Read `~/.config/passport-news/prefs.json` if it exists (it stays outside the repository).
Show the saved choices and ask whether to keep them; otherwise ask, in one question round:

- Focus areas (multi-select): A shares, Hong Kong, US stocks, macro data, policy,
  AI and chips, new energy and cars, consumption, property, other.
- Number of cards (default 20; at most 99) and the category mix.
- Domestic, overseas, or balanced coverage; time window (default the last 48 hours).
- Industries or themes to follow or avoid.

Save the answers back to the same file. Preferences choose topics only; never turn
them into personal buy/sell advice.

## 2. Research

Use web search and fetch. For every card, open at least one reputable source
(official releases, Xinhua, CCTV, Caixin, Yicai, STCN, 21st Century, Reuters,
Bloomberg, CNBC, FT, WSJ) and verify the date and every number. Drop an item you
cannot verify. Write in your own words; never copy source sentences.

## 3. Write the JSON

Write `build/news/<YYYY-MM-DD>.json` (`build/` is git-ignored):

```json
{
  "date": "2026-12-16",
  "items": [{
    "category": "<one of the five category words>",
    "title": "poster headline",
    "verdict": "one-sentence AI judgment",
    "stance": "positive",
    "summary": "factual overview with the key numbers",
    "source": "outlet name in Chinese",
    "date": "12-15",
    "url": "https://... (for review; not shown on the device)",
    "motif": "chip",
    "pages": {
      "chain":    {"text": "industry-chain view", "good": ["industry"], "risk": ["industry"]},
      "business": {"text": "commercial-application view", "good": ["..."], "risk": ["..."]},
      "long":     {"text": "1-3 year view", "good": ["..."], "risk": ["..."]}
    }
  }]
}
```

- `category`: the Chinese words for stocks, finance, tech, policy or economy (the keys of
  `ACCENTS` in `tools/news/news_pack.py`) set the accent colour (others are grey);
  `"accent": "#RRGGBB"` overrides it.
- `stance`: `positive`, `neutral` or `negative` (impact on the industries involved).
- `motif`: chip, candles_up, candles_down, battery, robot, building, globe, coins, car,
  rocket, server, factory, pill, house, oil, ship. `"image": "path.png"` (relative to
  the JSON) uses your own licensed picture instead.
- `good` / `risk`: 1-4 industry names each, never a specific stock.
- Layout limits are checked by the tool: title 3 lines (about 24 characters), verdict 2
  lines (about 22), summary 8 lines (about 100), each page text 4 lines (about 50),
  each industry 5 characters, source plus date one line.
- Characters must be in `assets/fonts/news_charset.txt` (ASCII, GB2312 and a few
  symbols). Rephrase rare names instead of using missing characters.

## 4. Build and check

```bash
python3 tools/news/news_pack.py build build/news/2026-12-16.json -o build/news/2026-12-16.pack --preview build/news/2026-12-16-preview
```

Fix every reported problem by rewriting the text and run again. Look at
`build/news/<date>-preview/sheet.png`, then show the user the list of titles with
dates and stances.

## 5. Write to the device (needs approval each time)

Ask before writing. Check the device with `ls /dev/cu.usbmodem*`; if none, ask the
user to switch it on and connect a data-capable USB-C cable. With an activated
ESP-IDF environment (or `pip install esptool`):

```bash
python3 tools/news/news_pack.py push build/news/2026-12-16.pack
```

The command writes only the `news` partition (the application and NVS are untouched),
then resets the board; its splash screen should show the daily-update label with the pack date.
Add `--port <device>` when several serial ports exist and `--dry-run` to print the
command only. If the splash says the built-in news is shown because the update pack is invalid,
rebuild and push again.

Report the cards written, the sources used, and that the analysis is AI commentary,
not investment advice.
