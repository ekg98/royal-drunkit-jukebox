#!/usr/bin/env python3
"""Save the page's fonts on this computer, so the jukebox looks right without an internet connection.

    python3 tools/get_fonts.py

Run it once, on a computer that is online. It reads the Google Fonts address from static/index.html, downloads the
font files into static/fonts/, and writes static/fonts/fonts.css. After that the jukebox serves the fonts itself
(restart not needed; reload the page). To use different fonts, see "Fonts and working offline" in the README.

    python3 tools/get_fonts.py --css-url "https://fonts.googleapis.com/css2?family=Audiowide&display=swap"
    python3 tools/get_fonts.py --out some/other/folder

Only the standard library is used. If anything goes wrong nothing is changed, and the message says what to try.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSS_URL = ("https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900"
                   "&family=Rajdhani:wght@500;600;700&display=swap")
# Google only hands out the small, modern WOFF2 files to a browser it recognises.
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
MAX_BYTES = 3 * 1024 * 1024
MAGIC = {".woff2": b"wOF2", ".woff": b"wOFF", ".ttf": b"\x00\x01\x00\x00", ".otf": b"OTTO"}

BLOCK = re.compile(r"(?:/\*\s*(?P<label>[^*]*?)\s*\*/\s*)?@font-face\s*\{(?P<body>[^}]*)\}", re.S)
URL = re.compile(r"url\(\s*['\"]?(?P<url>[^'\")\s]+)['\"]?\s*\)")


class FontError(Exception):
    pass


def google_css_url(index_html: str) -> str:
    """The Google Fonts address the page uses, or the default one."""
    match = re.search(r'href="(https://fonts\.googleapis\.com/[^"]*)"', index_html)
    return match.group(1).replace("&amp;", "&") if match else DEFAULT_CSS_URL


def fetch(url: str, limit: int = MAX_BYTES) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=30) as reply:
            data = reply.read(limit + 1)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise FontError(f"could not download {url}: {exc}") from exc
    if len(data) > limit:
        raise FontError(f"{url} is bigger than expected; not using it")
    return data


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "font"


def build(css_text: str, fetch_file=fetch) -> tuple[str, dict[str, bytes]]:
    """From Google's stylesheet make the local one, plus the font files it needs ({file name: bytes})."""
    blocks = list(BLOCK.finditer(css_text))
    if not blocks:
        raise FontError("the stylesheet had no @font-face rules (is the address a Google Fonts css2 address?)")
    names: dict[str, str] = {}          # remote url -> local file name; fonts shared by several weights are fetched once
    files: dict[str, bytes] = {}
    out: list[str] = []
    for match in blocks:
        body, label = match.group("body"), (match.group("label") or "").strip()
        family = re.search(r"font-family:\s*['\"]?([^;'\"]+)", body)
        found = URL.search(body)
        if not family or not found:
            raise FontError("a @font-face rule had no font-family or url")
        remote = found.group("url")
        if not remote.startswith(("https://", "http://")):
            raise FontError(f"unexpected font address: {remote}")
        if remote not in names:
            ext = Path(remote.split("?")[0]).suffix.lower()
            if ext not in MAGIC:
                raise FontError(f"unexpected font file type: {remote}")
            data = fetch_file(remote)
            if not data.startswith(MAGIC[ext]):
                raise FontError(f"{remote} is not a font file (a block page or an error?)")
            local = f"{slug(family.group(1))}-{slug(label) if label else 'all'}-{hashlib.sha1(remote.encode()).hexdigest()[:6]}{ext}"
            names[remote] = local
            files[local] = data
        rule = URL.sub(f"url({names[remote]})", body, count=1)
        out.append((f"/* {label} */\n" if label else "") + "@font-face {" + rule + "}")
    header = ("/* Saved by tools/get_fonts.py so the jukebox works without internet. Safe to delete this whole folder:\n"
              "   the page then goes back to Google Fonts. */\n")
    return header + "\n".join(out) + "\n", files


def install(css: str, files: dict[str, bytes], out_dir: Path) -> None:
    """Write the font files, then the stylesheet last, so a half-finished run never leaves a stylesheet behind."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        tmp = out_dir / (name + ".tmp")
        tmp.write_bytes(data)
        os.replace(tmp, out_dir / name)
    tmp = out_dir / "fonts.css.tmp"
    tmp.write_text(css, encoding="utf-8")
    os.replace(tmp, out_dir / "fonts.css")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Save the jukebox page's fonts on this computer.")
    parser.add_argument("--css-url", help="Google Fonts address to use (default: the one in static/index.html)")
    parser.add_argument("--out", type=Path, default=ROOT / "static" / "fonts", help="folder for the fonts (default: static/fonts)")
    args = parser.parse_args(argv)

    index = ROOT / "static" / "index.html"
    url = args.css_url or google_css_url(index.read_text(encoding="utf-8") if index.is_file() else "")
    try:
        print(f"Reading the font list from {url}")
        css, files = build(fetch(url).decode("utf-8", "replace"))
        install(css, files, args.out)
    except (FontError, OSError) as exc:
        print(f"\nCould not save the fonts: {exc}", file=sys.stderr)
        print("Nothing was changed. Check that this computer is online and try again, or follow the manual steps under\n"
              '"Fonts and working offline" in the README.', file=sys.stderr)
        return 1
    total = sum(len(data) for data in files.values())
    print(f"Saved {len(files)} font files ({total / 1024:.0f} KB) and fonts.css in {args.out}")
    print("Reload the jukebox page; it now loads its fonts from this computer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
