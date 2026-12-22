"""Validate local links and asset references in the static learning portal."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

SITE_ROOT = Path(__file__).resolve().parents[1] / "site"
LINK_ATTRIBUTES = {"href", "src", "poster"}


class LinkCollector(HTMLParser):
    """Collect local URL references from HTML attributes."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name in LINK_ATTRIBUTES and value:
                self.links.append(value)


def resolve_local_target(page: Path, url: str) -> Path | None:
    """Resolve a local HTML asset reference, ignoring external and fragment URLs."""
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc or not parsed.path:
        return None
    target = (page.parent / unquote(parsed.path)).resolve()
    if target.is_dir():
        target = target / "index.html"
    return target


def main() -> int:
    """Validate all local references in published HTML pages."""
    pages = sorted(SITE_ROOT.rglob("*.html"))
    failures: list[str] = []
    checked = 0
    for page in pages:
        parser = LinkCollector()
        parser.feed(page.read_text(encoding="utf-8"))
        for url in parser.links:
            target = resolve_local_target(page, url)
            if target is None:
                continue
            checked += 1
            if not target.is_file():
                failures.append(f"{page.relative_to(SITE_ROOT)} -> {url}")
    if failures:
        print("Broken local site references:")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"Validated {checked} local references across {len(pages)} HTML pages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
