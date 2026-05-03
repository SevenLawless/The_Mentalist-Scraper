# IMDb list episode-title scraper

CLI that collects episode-style poster titles from an IMDb **list** in grid view (e.g. `S1.E1 · The Mentalist`) by targeting `a.ipc-poster-card__title.gli-ep-title`. URL mode uses **Playwright** (Chromium), scrolls to load lazy grids, and **deduplicates** titles in order. For a saved page, use `**--html`** with BeautifulSoup—handy when headless access is awkward.

## Setup

Python 3.10+ recommended.

```bash
pip install -r requirements.txt
playwright install chromium
```

## Usage

Default: one title per line on stdout.

```bash
python scrape_imdb_list.py "https://www.imdb.com/list/YOUR_LIST_ID/?view=grid"
```

- `**-o FILE**` — write UTF-8 output to a file instead of stdout (works with `--json` / `--csv` too).
- `**--json**` / `**--csv**` — JSON array or single-column CSV.
- `**--html FILE**` — parse saved HTML (use URL *or* `--html`, not both).
- `**--headed*`* — visible Chromium if headless is blocked.
- `**--timeout MS**` — Playwright timeouts (default `60000`).

Run `python scrape_imdb_list.py --help` for full options.

## Notes

Respect IMDb’s terms of service and robots rules if you automate requests.