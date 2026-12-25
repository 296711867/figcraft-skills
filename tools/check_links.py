#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify zero broken relative Markdown links and image paths across the entire repository."""
from __future__ import annotations

from pathlib import Path
import re

REPO = Path(__file__).resolve().parent.parent
MD_LINK_RE = re.compile(r"!?(?:\[[^\]]*\])\(([^)]+)\)")
HTML_SRC_RE = re.compile(r'(?:src|href)="([^"]+)"')


def main() -> int:
    bad: list[str] = []
    checked = 0
    for md in sorted(REPO.rglob("*.md")):
        if ".git" in md.parts:
            continue
        text = md.read_text(encoding="utf-8", errors="replace")
        # Strip fenced code blocks so example links inside code aren't misread
        cleaned = re.sub(r"```.*?```", "", text, flags=re.S)
        for rx in (MD_LINK_RE, HTML_SRC_RE):
            for m in rx.finditer(cleaned):
                parts = m.group(1).strip().split()
                if not parts:
                    continue
                raw = parts[0].split("#", 1)[0]
                if not raw or raw.startswith(("http://", "https://", "mailto:", "data:", "#")) or "<" in raw or "*" in raw:
                    continue
                checked += 1
                target = (md.parent / raw).resolve()
                if not target.exists():
                    bad.append(f"{md.relative_to(REPO).as_posix()} -> {raw}")
    if bad:
        print(f"[FAIL] {len(bad)} broken link(s) found (checked {checked}):")
        for b in bad:
            print("  -", b)
        return 1
    print(f"[PASS] All {checked} local Markdown/image links verified across repository.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
