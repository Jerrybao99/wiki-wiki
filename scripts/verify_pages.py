#!/usr/bin/env python3
"""Structure, frontmatter schema, naming, alias, stub-rot, and contradiction checks."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from wiki_common import (
    CONTRADICTION_CALLOUT_RE,
    CONTRADICTION_TAG,
    PAGE_STATUSES,
    PAGE_TYPES,
    RAW_DIR,
    RAW_PREFIX,
    REQUIRED_DIRS,
    REQUIRED_FILES,
    REQUIRED_FM_FIELDS,
    TYPE_TO_DIR,
    WIKI_DIR,
    WIKILINK_FULL_RE,
    has_raw_symlink_component,
    is_valid_iso_date,
    is_valid_raw_source_path,
    iter_wiki_content_pages,
    parse_yaml_frontmatter,
    split_frontmatter,
    strip_fences,
)


@dataclass
class CheckResult:
    name: str
    status: str  # "PASS" | "WARN" | "FAIL"
    summary: str
    details: list[str] = field(default_factory=list)


@dataclass
class WikiPage:
    path: Path
    rel_path: str
    stem: str
    subdir: str | None
    data: dict[str, Any]
    body: str
    fm_errors: list[str]


def as_str_list(value: Any, allow_none: bool = True) -> list[str] | None:
    if value is None and allow_none:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return None
    return value


def load_wiki_pages(root: Path) -> list[WikiPage]:
    """Read and parse frontmatter for all wiki content pages."""
    wiki_dir = root / WIKI_DIR
    pages: list[WikiPage] = []
    for path in iter_wiki_content_pages(root):
        rel = path.relative_to(root).as_posix()
        wiki_rel = path.relative_to(wiki_dir)
        subdir = wiki_rel.parts[0] if len(wiki_rel.parts) >= 2 else None
        text = path.read_text(encoding="utf-8")
        fm_block, body, split_err = split_frontmatter(text)
        errors: list[str] = []
        data: dict[str, Any] = {}
        if split_err:
            errors.append(split_err)
        elif fm_block is None:
            errors.append("missing YAML frontmatter")
        else:
            data, parse_errs = parse_yaml_frontmatter(fm_block)
            errors.extend(parse_errs)
        pages.append(WikiPage(path, rel, path.stem, subdir, data, body, errors))
    return pages


def check_structure(root: Path) -> CheckResult:
    """Check required skeleton directories and files exist."""
    problems = [f"missing dir: {d}" for d in REQUIRED_DIRS if not (root / d).is_dir()] + [
        f"missing file: {f}" for f in REQUIRED_FILES if not (root / f).is_file()
    ]
    if problems:
        return CheckResult("structure", "FAIL", f"{len(problems)} missing skeleton item(s)", problems)
    return CheckResult(
        "structure",
        "PASS",
        f"all {len(REQUIRED_DIRS)} dirs and {len(REQUIRED_FILES)} required files exist",
    )


def _validate_page_sources(
    page: WikiPage, page_type: Any, raw_root: Path, root: Path, fails: list[str]
) -> None:
    sources = as_str_list(page.data["sources"], allow_none=True)
    if sources is None:
        fails.append(f"{page.rel_path}: sources must be a list of {RAW_PREFIX} paths")
        return
    if not sources and page_type != "overview":
        fails.append(f"{page.rel_path}: sources cannot be empty for type {page_type!r}")
        return
    for src in sources:
        if not src.startswith(RAW_PREFIX):
            fails.append(f"{page.rel_path}: source must start with {RAW_PREFIX}: {src!r}")
            continue
        if not is_valid_raw_source_path(src):
            fails.append(
                f"{page.rel_path}: source must be {RAW_PREFIX}<file>, "
                f"{RAW_PREFIX}YYYY/<file>, or {RAW_PREFIX}YYYY/MM/<file> (.md/.pdf): {src!r}"
            )
            continue
        if has_raw_symlink_component(root, src):
            fails.append(f"{page.rel_path}: symlink is forbidden under {RAW_PREFIX}: {src!r}")
            continue
        target = (root / src).resolve()
        if not target.is_relative_to(raw_root):
            fails.append(f"{page.rel_path}: source escapes {RAW_PREFIX}: {src!r}")
        elif not target.is_file():
            fails.append(f"{page.rel_path}: source file not found: {src!r}")


def check_frontmatter(root: Path, pages: list[WikiPage]) -> list[CheckResult]:
    """Validate YAML frontmatter schema, type/subdir alignment, and title match."""
    raw_root = (root / RAW_DIR).resolve()
    fails: list[str] = []
    warns: list[str] = []

    for page in pages:
        if page.fm_errors:
            fails.extend(f"{page.rel_path}: {err}" for err in page.fm_errors)
            continue
        data = page.data
        missing = [f for f in REQUIRED_FM_FIELDS if f not in data]
        if missing:
            fails.append(f"{page.rel_path}: missing required field(s): {', '.join(missing)}")
            continue

        title = data["title"]
        if not isinstance(title, str) or not title.strip():
            fails.append(f"{page.rel_path}: title must be a non-empty string")
        elif title.strip() != page.stem:
            warns.append(f"{page.rel_path}: title {title!r} differs from filename {page.stem!r}")

        page_type = data["type"]
        if page_type not in PAGE_TYPES:
            fails.append(f"{page.rel_path}: invalid type {page_type!r}")
        elif page.subdir != TYPE_TO_DIR[page_type]:
            fails.append(f"{page.rel_path}: type {page_type!r} mismatches subdir {page.subdir!r}")

        if not isinstance(data["summary"], str) or not data["summary"].strip():
            fails.append(f"{page.rel_path}: summary must be a non-empty string")
        for list_field in ("tags", "aliases"):
            if as_str_list(data[list_field], allow_none=True) is None:
                fails.append(f"{page.rel_path}: {list_field} must be a list of strings")
        if data["status"] not in PAGE_STATUSES:
            fails.append(f"{page.rel_path}: invalid status {data['status']!r}")
        if not isinstance(data["reviewed"], bool):
            fails.append(
                f"{page.rel_path}: reviewed must be bool (got {type(data['reviewed']).__name__})"
            )

        _validate_page_sources(page, page_type, raw_root, root, fails)

        if "source_url" in data:
            if page_type != "source":
                fails.append(f"{page.rel_path}: source_url is only allowed on type='source'")
            elif data["source_url"] is not None and not isinstance(data["source_url"], str):
                fails.append(f"{page.rel_path}: source_url must be a string")

        if "related" in data and data["related"] is not None:
            related = as_str_list(data["related"], allow_none=False)
            if related is None:
                fails.append(
                    f'{page.rel_path}: related must be a list of quoted "[[wikilink]]" strings'
                )
            else:
                for item in related:
                    if not WIKILINK_FULL_RE.match(item.strip()):
                        fails.append(f"{page.rel_path}: related entry must be a wikilink: {item!r}")

        for date_field in ("created", "updated"):
            if not is_valid_iso_date(data[date_field]):
                fails.append(f"{page.rel_path}: {date_field} must be valid YYYY-MM-DD")

    results = [
        CheckResult("frontmatter", "FAIL", f"{len(fails)} frontmatter issue(s)", fails)
        if fails
        else CheckResult("frontmatter", "PASS", f"all {len(pages)} content page(s) match schema")
    ]
    if warns:
        results.append(
            CheckResult("title-match", "WARN", f"{len(warns)} title/filename mismatch(es)", warns)
        )
    return results


def check_page_rules(pages: list[WikiPage], today: dt.date) -> list[CheckResult]:
    """Check filename uniqueness, alias collisions, stub-rot (>30d), and contradiction tags."""
    results: list[CheckResult] = []

    stem_map: dict[str, list[str]] = {}
    for page in pages:
        stem_map.setdefault(page.stem, []).append(page.rel_path)
    dup_stems = [
        f"{stem}: {', '.join(paths)}" for stem, paths in sorted(stem_map.items()) if len(paths) > 1
    ]
    results.append(
        CheckResult("unique-names", "FAIL", f"{len(dup_stems)} duplicate filename(s)", dup_stems)
        if dup_stems
        else CheckResult("unique-names", "PASS", f"all {len(pages)} page filenames unique")
    )

    stem_owners: dict[str, set[str]] = {}
    alias_owners: dict[str, list[str]] = {}
    for page in pages:
        stem_owners.setdefault(page.stem.lower(), set()).add(page.rel_path)
        for alias in as_str_list(page.data.get("aliases"), allow_none=True) or []:
            key = alias.strip().lower()
            if key:
                alias_owners.setdefault(key, []).append(page.rel_path)

    collisions: list[str] = []
    for key, owners in sorted(alias_owners.items()):
        uniq = sorted(set(owners))
        if len(uniq) > 1:
            collisions.append(f"alias {key!r} shared by {', '.join(uniq)}")
        other_stems = stem_owners.get(key, set()) - set(uniq)
        if other_stems:
            collisions.append(
                f"alias {key!r} on {', '.join(uniq)} collides with page {', '.join(sorted(other_stems))}"
            )
    results.append(
        CheckResult("aliases", "FAIL", f"{len(collisions)} alias collision(s)", collisions)
        if collisions
        else CheckResult("aliases", "PASS", "no alias collisions")
    )

    stale_stubs: list[str] = []
    for page in pages:
        if page.data.get("status") == "stub" and is_valid_iso_date(page.data.get("created")):
            age = (today - dt.date.fromisoformat(page.data["created"])).days
            if age > 30:
                stale_stubs.append(f"{page.rel_path} ({age} days old)")
    results.append(
        CheckResult("stub-rot", "WARN", f"{len(stale_stubs)} stale stub(s)", stale_stubs)
        if stale_stubs
        else CheckResult("stub-rot", "PASS", "no stale stub pages (>30d)")
    )

    contra_issues: list[str] = []
    for page in pages:
        body_clean = strip_fences(page.body)
        has_callout = any(CONTRADICTION_CALLOUT_RE.match(ln.strip()) for ln in body_clean.splitlines())
        tags = as_str_list(page.data.get("tags"), allow_none=True) or []
        has_tag = CONTRADICTION_TAG in tags
        if has_callout and not has_tag:
            contra_issues.append(f"{page.rel_path}: has [!contradiction] but missing tag '{CONTRADICTION_TAG}'")
        elif has_tag and not has_callout:
            contra_issues.append(f"{page.rel_path}: has tag '{CONTRADICTION_TAG}' but no [!contradiction]")
    results.append(
        CheckResult("contradictions", "FAIL", f"{len(contra_issues)} contradiction tag mismatch(es)", contra_issues)
        if contra_issues
        else CheckResult("contradictions", "PASS", "contradiction callouts and tags aligned")
    )
    return results
