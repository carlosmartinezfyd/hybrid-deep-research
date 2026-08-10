#!/usr/bin/env python3
"""Deterministic structural validation for Hybrid Deep Research reports.

No third-party dependencies.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

CITATION_RE = re.compile(r"\[(S\d+)\]")
SOURCE_LINE_RE = re.compile(r"^\[(S\d+)\]\s+.+?—\s+(https?://\S+)")
URL_RE = re.compile(r"https?://[^\s)>]+")
FRONTMATTER_COUNT_RE = re.compile(r"^sources_count:\s*(\d+)\s*$", re.MULTILINE)
FRONTMATTER_STATUS_RE = re.compile(r"^status:\s*([^\n]+)$", re.MULTILINE)
SEMANTIC_VERIFICATION_RE = re.compile(r"^verification:\s*([^\n]+)$", re.MULTILINE)
VALIDATION_RE = re.compile(r"^deterministic_validation:\s*([^\n]+)$", re.MULTILINE)

EXEMPT_PREFIXES = ("Method:", "Note:")


def normalize_url(url: str) -> str:
    url = url.rstrip(".,;:")
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((scheme, netloc, path, parts.query, ""))


def split_frontmatter(text: str) -> tuple[str, str]:
    if not text.startswith("---\n"):
        return "", text
    end = text.find("\n---\n", 4)
    if end == -1:
        return "", text
    return text[4:end], text[end + 5 :]


def split_sources(body: str) -> tuple[str, str]:
    match = re.search(r"(?m)^##\s+Sources\s*$", body)
    if not match:
        return body, ""
    return body[: match.start()], body[match.end() :]


def prose_blocks(narrative: str) -> list[tuple[int, str]]:
    """Return factual prose paragraphs, excluding headings/code/tables/lists."""
    lines = narrative.splitlines()
    blocks: list[tuple[int, str]] = []
    current: list[str] = []
    start = 0
    in_fence = False

    def flush() -> None:
        nonlocal current, start
        if current:
            text = " ".join(part.strip() for part in current).strip()
            if text:
                blocks.append((start, text))
        current = []
        start = 0

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            flush()
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not stripped:
            flush()
            continue
        if (
            stripped.startswith("#")
            or stripped.startswith("|")
            or stripped.startswith("-")
            or stripped.startswith("*")
            or re.match(r"^\d+[.)]\s", stripped)
            or stripped.startswith(">")
            or stripped.startswith("<details")
            or stripped.startswith("</details")
            or stripped.startswith("<summary")
        ):
            flush()
            continue
        if not current:
            start = idx
        current.append(line)

    flush()
    return blocks


def load_registry(path: Path) -> dict[str, dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    sources = data.get("sources")
    if not isinstance(sources, list):
        raise ValueError("registry must contain a 'sources' list")

    registry: dict[str, dict] = {}
    for item in sources:
        source_id = item.get("id")
        url = item.get("url")
        if not isinstance(source_id, str) or not re.fullmatch(r"S\d+", source_id):
            raise ValueError(f"invalid registry source id: {source_id!r}")
        if source_id in registry:
            raise ValueError(f"duplicate registry source id: {source_id}")
        if not isinstance(url, str) or not url.startswith(("http://", "https://")):
            raise ValueError(f"registry source {source_id} has invalid URL")
        registry[source_id] = item
    return registry


def validate(report_path: Path, registry_path: Path) -> list[str]:
    errors: list[str] = []
    text = report_path.read_text(encoding="utf-8")
    frontmatter, body = split_frontmatter(text)
    narrative, sources_text = split_sources(body)

    try:
        registry = load_registry(registry_path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return [f"registry error: {exc}"]

    cited_ids = set(CITATION_RE.findall(narrative))
    unknown_citations = sorted(cited_ids - registry.keys())
    if unknown_citations:
        errors.append("unknown citation IDs in narrative: " + ", ".join(unknown_citations))

    source_entries: dict[str, str] = {}
    for line in sources_text.splitlines():
        match = SOURCE_LINE_RE.match(line.strip())
        if not match:
            continue
        source_id, url = match.groups()
        if source_id in source_entries:
            errors.append(f"duplicate source entry: {source_id}")
            continue
        source_entries[source_id] = url.rstrip(".,;:")

    if not source_entries:
        errors.append("no parseable source entries under '## Sources'")

    unknown_entries = sorted(set(source_entries) - registry.keys())
    if unknown_entries:
        errors.append("source entries absent from registry: " + ", ".join(unknown_entries))

    for source_id, report_url in source_entries.items():
        if source_id not in registry:
            continue
        registry_url = registry[source_id]["url"]
        if normalize_url(report_url) != normalize_url(registry_url):
            errors.append(
                f"source URL mismatch for {source_id}: report={report_url!r}, registry={registry_url!r}"
            )

    missing_entries = sorted(cited_ids - source_entries.keys())
    if missing_entries:
        errors.append("cited IDs missing from Sources section: " + ", ".join(missing_entries))

    count_match = FRONTMATTER_COUNT_RE.search(frontmatter)
    if not count_match:
        errors.append("frontmatter is missing sources_count")
    else:
        declared_count = int(count_match.group(1))
        actual_count = len(source_entries)
        if declared_count != actual_count:
            errors.append(
                f"sources_count mismatch: frontmatter={declared_count}, published={actual_count}"
            )

    narrative_urls = sorted(set(URL_RE.findall(narrative)))
    if narrative_urls:
        errors.append("raw URLs found outside Sources section: " + ", ".join(narrative_urls))

    for line_no, paragraph in prose_blocks(narrative):
        if paragraph.startswith(EXEMPT_PREFIXES):
            continue
        if not CITATION_RE.search(paragraph):
            preview = paragraph[:120] + ("…" if len(paragraph) > 120 else "")
            errors.append(f"uncited factual prose paragraph near line {line_no}: {preview}")

    status_match = FRONTMATTER_STATUS_RE.search(frontmatter)
    semantic_match = SEMANTIC_VERIFICATION_RE.search(frontmatter)
    validation_match = VALIDATION_RE.search(frontmatter)
    status = status_match.group(1).strip() if status_match else None
    semantic_status = semantic_match.group(1).strip() if semantic_match else None
    deterministic_status = validation_match.group(1).strip() if validation_match else None

    # Before the validator runs, a draft may say deterministic_validation: pending.
    # A report that already claims confirmed must have passed both verification layers.
    if status == "confirmed" and semantic_status != "passed":
        errors.append(
            "status is confirmed but semantic verification is not 'passed'"
        )
    if status == "confirmed" and deterministic_status != "passed":
        errors.append(
            "status is confirmed but deterministic_validation is not 'passed'"
        )

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--registry", required=True, type=Path)
    args = parser.parse_args(argv)

    errors = validate(args.report, args.registry)
    if errors:
        print("VALIDATION: FAIL")
        for error in errors:
            print(f"- {error}")
        return 1

    print("VALIDATION: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
