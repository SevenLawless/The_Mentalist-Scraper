#!/usr/bin/env python3
"""
Scrape episode card titles from an IMDb list page (grid view), e.g. "S1.E1 · Show Name".
Supports live URL via Playwright or a saved HTML file via BeautifulSoup.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from contextlib import nullcontext
from pathlib import Path
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from playwright.sync_api import Page

# Include .gli-ep-title so we only get episode lines like "S1.E1 · …", not rank-only titles.
TITLE_SELECTOR = "a.ipc-poster-card__title.gli-ep-title"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
VIEWPORT = {"width": 1280, "height": 720}

SCROLL_MAX_ROUNDS = 40
SCROLL_PAUSE_MS = 450
SCROLL_STABLE_ROUNDS = 3


def dedupe_titles(titles: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in titles:
        t = " ".join(raw.split()).strip()
        if not t or t in seen:
            continue
        seen.add(t)
        out.append(t)
    return out


def scrape_from_html(html_path: Path) -> list[str]:
    from bs4 import BeautifulSoup

    text = html_path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(text, "lxml")
    titles = [
        " ".join(a.get_text().split())
        for a in soup.select(TITLE_SELECTOR)
    ]
    return dedupe_titles(titles)


def _scroll_until_stable(page: Page, max_rounds: int = SCROLL_MAX_ROUNDS) -> None:
    """Lazy-loaded grids may need scrolling before all poster cards exist in the DOM."""
    last = -1
    stable = 0
    for _ in range(max_rounds):
        count = page.locator(TITLE_SELECTOR).count()
        if count == last:
            stable += 1
            if stable >= SCROLL_STABLE_ROUNDS:
                break
        else:
            stable = 0
            last = count
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(SCROLL_PAUSE_MS)


def scrape_from_url(url: str, *, headless: bool, timeout_ms: int) -> list[str]:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        try:
            context = browser.new_context(viewport=VIEWPORT, user_agent=USER_AGENT)
            try:
                page = context.new_page()
                page.set_default_timeout(timeout_ms)
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_selector(TITLE_SELECTOR, timeout=timeout_ms)
                _scroll_until_stable(page)
                raw = page.locator(TITLE_SELECTOR).all_inner_texts()
            finally:
                context.close()
        finally:
            browser.close()

    titles = [" ".join(s.split()) for s in raw]
    return dedupe_titles(titles)


def write_output(
    titles: list[str],
    *,
    as_json: bool,
    as_csv: bool,
    out: TextIO,
) -> None:
    if as_json:
        json.dump(titles, out, ensure_ascii=False, indent=2)
        out.write("\n")
        return
    if as_csv:
        w = csv.writer(out, lineterminator="\n")
        for t in titles:
            w.writerow([t])
        return
    for t in titles:
        out.write(t + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scrape IMDb list poster-card titles (e.g. S1.E1 · The Mentalist)."
    )
    parser.add_argument(
        "url",
        nargs="?",
        default=None,
        help="IMDb list URL (e.g. https://www.imdb.com/list/ls.../?view=grid)",
    )
    parser.add_argument(
        "--html",
        type=Path,
        metavar="FILE",
        help="Parse titles from a saved page (Save As HTML) instead of fetching the URL.",
    )
    parser.add_argument("--json", action="store_true", help="Print a JSON array of titles.")
    parser.add_argument("--csv", action="store_true", help="Print CSV with one column per line.")
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Run Chromium with UI (sometimes helps when headless is blocked).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=60_000,
        metavar="MS",
        help="Navigation / selector timeout in milliseconds (default: 60000).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        metavar="FILE",
        help="Write results to this text file (UTF-8) instead of printing to stdout.",
    )
    args = parser.parse_args()

    if args.json and args.csv:
        print("Choose at most one of --json and --csv.", file=sys.stderr)
        return 2

    if args.html is not None:
        if args.url is not None:
            print("Use either a URL or --html, not both.", file=sys.stderr)
            return 2
        if not args.html.is_file():
            print(f"Not a file: {args.html}", file=sys.stderr)
            return 1
        titles = scrape_from_html(args.html)
    else:
        if not args.url:
            parser.print_help()
            print("\nError: provide a list URL or --html FILE.", file=sys.stderr)
            return 2
        titles = scrape_from_url(
            args.url,
            headless=not args.headed,
            timeout_ms=args.timeout,
        )

    out_cm = (
        open(args.output, "w", encoding="utf-8", newline="")
        if args.output is not None
        else nullcontext(sys.stdout)
    )
    with out_cm as out:
        write_output(titles, as_json=args.json, as_csv=args.csv, out=out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
