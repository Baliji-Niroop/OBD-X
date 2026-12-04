"""Validate local Markdown links and image targets without network access."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import sys
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_PARTS = {
    ".git",
    ".venv",
    ".pytest_cache",
    ".playwright-mcp",
    "__pycache__",
    "build",
    "dist",
    "node_modules",
}
LINK_PATTERN = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
HEADING_PATTERN = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")


def _heading_anchors(markdown: str) -> set[str]:
    anchors: set[str] = set()
    counts: Counter[str] = Counter()
    for line in markdown.splitlines():
        match = HEADING_PATTERN.match(line)
        if not match:
            continue
        heading = re.sub(r"`([^`]*)`", r"\1", match.group(1)).lower()
        slug = re.sub(r"[^\w -]", "", heading, flags=re.UNICODE)
        slug = re.sub(r"\s+", "-", slug.strip())
        ordinal = counts[slug]
        counts[slug] += 1
        anchors.add(f"{slug}-{ordinal}" if ordinal else slug)
    return anchors


def validate() -> tuple[int, list[str], int]:
    markdown_files = [
        path
        for path in ROOT.rglob("*.md")
        if not EXCLUDED_PARTS.intersection(path.relative_to(ROOT).parts)
    ]
    broken: list[str] = []
    checked = 0
    heading_cache: dict[Path, set[str]] = {}

    for source in markdown_files:
        content = source.read_text(encoding="utf-8", errors="replace")
        for raw_target in LINK_PATTERN.findall(content):
            target = raw_target.strip()
            if target.startswith("<") and ">" in target:
                target = target[1 : target.index(">")]
            else:
                target = target.split(maxsplit=1)[0]
            target = unquote(target)
            if not target or target.startswith(
                ("http://", "https://", "mailto:", "data:", "javascript:")
            ):
                continue
            if target.startswith("#"):
                candidate = source.resolve()
                fragment = target[1:]
            else:
                path_part, separator, fragment = target.partition("#")
                candidate = (source.parent / path_part).resolve()
                fragment = fragment if separator else ""

            checked += 1
            if not candidate.exists():
                broken.append(f"{source.relative_to(ROOT)} -> {raw_target}")
                continue
            if fragment and candidate.suffix.lower() == ".md":
                if candidate not in heading_cache:
                    heading_cache[candidate] = _heading_anchors(
                        candidate.read_text(encoding="utf-8", errors="replace")
                    )
                if fragment not in heading_cache[candidate]:
                    broken.append(
                        f"{source.relative_to(ROOT)} -> {raw_target} (missing heading)"
                    )

    return len(markdown_files), broken, checked


def main() -> int:
    markdown_count, broken, checked = validate()
    print(
        f"Scanned {markdown_count} Markdown files and checked "
        f"{checked} local links/images."
    )
    if broken:
        for item in broken:
            print(f"BROKEN: {item}")
        return 1
    print("All local Markdown links, fragments, and image targets resolve.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
