#!/usr/bin/env python3
"""Links, orphans, manifest/SHA256, log, index, and inbox reconciliation checks."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from verify_pages import CheckResult, WikiPage, as_str_list
from wiki_common import (
    DIR_TO_TYPE,
    INBOX_DIR,
    INDEX_ENTRY_RE,
    INDEX_H2_RE,
    INDEX_REL_PATH,
    INDEX_SECTIONS,
    LOG_ANY_DATED_HEADING_RE,
    LOG_HEADING_RE,
    LOG_NO_MATERIAL_RE,
    LOG_RAW_LINE_RE,
    LOG_REL_PATH,
    MANIFEST_STATUSES,
    RAW_DIR,
    RAW_PREFIX,
    SHA256_RE,
    SKIP_WIKI_FILES,
    TYPE_TO_INDEX_SECTION,
    WIKI_DIR,
    WIKILINK_OR_EMBED_RE,
    has_raw_symlink_component,
    is_ignored_vault_path,
    is_valid_iso_date,
    is_valid_raw_source_path,
    iter_raw_files,
    load_manifest,
    sha256_file,
    strip_fences,
    strip_inline_code,
)

@dataclass(frozen=True)
class _VaultIndex:
    rel_paths: set[str]
    rel_paths_lower: dict[str, str | None]
    basenames_exact: dict[str, str]
    basenames_lower: dict[str, str | None]
    md_stems_exact: dict[str, str]
    md_stems_lower: dict[str, str | None]


@dataclass(frozen=True)
class _WikiIndex:
    stems_exact: dict[str, str]
    rel_no_ext_exact: dict[str, str]
    rel_no_ext_lower: dict[str, str | None]


def _record_unique(table: dict[str, str | None], key: str, value: str) -> None:
    """Record key -> value if unique, or mark key ambiguous (None) on distinct collision."""
    if key not in table:
        table[key] = value
    elif table[key] != value:
        table[key] = None


def _normalize_link_target(raw_target: str) -> str:
    target = raw_target.split("|", 1)[0].split("#", 1)[0].strip()
    while target.startswith("./"):
        target = target[2:]
    return target


def _build_vault_file_index(root: Path) -> _VaultIndex:
    rel_paths: set[str] = set()
    rel_paths_lower: dict[str, str | None] = {}
    basenames_exact: dict[str, str] = {}
    basenames_lower: dict[str, str | None] = {}
    md_stems_exact: dict[str, str] = {}
    md_stems_lower: dict[str, str | None] = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not is_ignored_vault_path(Path(d)))
        cur = Path(dirpath)
        for name in sorted(filenames):
            if is_ignored_vault_path(Path(name)):
                continue
            path = cur / name
            if not path.is_file():
                continue
            rel_posix = path.relative_to(root).as_posix()
            rel_paths.add(rel_posix)
            _record_unique(rel_paths_lower, rel_posix.lower(), rel_posix)
            basenames_exact.setdefault(name, rel_posix)
            _record_unique(basenames_lower, name.lower(), rel_posix)
            if path.suffix.lower() == ".md":
                md_stems_exact.setdefault(path.stem, rel_posix)
                _record_unique(md_stems_lower, path.stem.lower(), rel_posix)
    return _VaultIndex(
        rel_paths=rel_paths,
        rel_paths_lower=rel_paths_lower,
        basenames_exact=basenames_exact,
        basenames_lower=basenames_lower,
        md_stems_exact=md_stems_exact,
        md_stems_lower=md_stems_lower,
    )


def _build_wiki_index(root: Path, wiki_dir: Path, all_wiki_md: list[Path]) -> _WikiIndex:
    stems_exact: dict[str, str] = {}
    rel_no_ext_exact: dict[str, str] = {}
    rel_no_ext_lower: dict[str, str | None] = {}
    for path in all_wiki_md:
        rel_posix = path.relative_to(root).as_posix()
        stems_exact.setdefault(path.stem, rel_posix)
        for base in (root, wiki_dir):
            rel_no_ext = path.relative_to(base).with_suffix("").as_posix()
            rel_no_ext_exact.setdefault(rel_no_ext, rel_posix)
            _record_unique(rel_no_ext_lower, rel_no_ext.lower(), rel_posix)
    return _WikiIndex(
        stems_exact=stems_exact,
        rel_no_ext_exact=rel_no_ext_exact,
        rel_no_ext_lower=rel_no_ext_lower,
    )


def _resolve_embed_exact(target: str, vault: _VaultIndex) -> str | None:
    if "/" in target:
        if target in vault.rel_paths:
            return target
        if f"{target}.md" in vault.rel_paths:
            return f"{target}.md"
        suffix = f"/{target}"
        suffix_md = f"/{target}.md"
        for real_path in sorted(vault.rel_paths):
            if real_path.endswith(suffix) or real_path.endswith(suffix_md):
                return real_path
        return None
    matched = vault.basenames_exact.get(target) or vault.md_stems_exact.get(target)
    if matched is not None:
        return matched
    if target.lower().endswith(".md"):
        return vault.md_stems_exact.get(target[:-3])
    return None


def _resolve_embed_lower(target: str, vault: _VaultIndex) -> str | None:
    target_lower = target.lower()
    if "/" in target:
        if target_lower in vault.rel_paths_lower:
            return vault.rel_paths_lower[target_lower]
        if f"{target_lower}.md" in vault.rel_paths_lower:
            return vault.rel_paths_lower[f"{target_lower}.md"]
        suffix_lower = f"/{target_lower}"
        suffix_md_lower = f"/{target_lower}.md"
        lower_matches = [
            p
            for p in vault.rel_paths
            if p.lower().endswith(suffix_lower) or p.lower().endswith(suffix_md_lower)
        ]
        return lower_matches[0] if len(lower_matches) == 1 else None
    matched = vault.basenames_lower.get(target_lower)
    if matched is not None:
        return matched
    matched = vault.md_stems_lower.get(target_lower)
    if matched is not None:
        return matched
    if target_lower.endswith(".md"):
        return vault.md_stems_lower.get(target_lower[:-3])
    return None


def _resolve_embed(raw_target: str, vault: _VaultIndex) -> str | None:
    target = _normalize_link_target(raw_target)
    if not target:
        return ""
    matched = _resolve_embed_exact(target, vault)
    if matched is not None:
        return matched
    return _resolve_embed_lower(target, vault)


def _resolve_wikilink(raw_target: str, wiki: _WikiIndex, vault: _VaultIndex) -> str | None:
    target = _normalize_link_target(raw_target)
    if not target or target.startswith(("http://", "https://")):
        return ""
    norm = target[:-3] if target.lower().endswith(".md") else target
    norm_lower = norm.lower()

    # Phase 1: exact matches across wiki and vault
    if "/" not in norm:
        matched = wiki.stems_exact.get(norm)
        if matched is not None:
            return matched
        matched = _resolve_embed_exact(target, vault)
        if matched is not None:
            return matched
    else:
        matched = wiki.rel_no_ext_exact.get(norm)
        if matched is not None:
            return matched
        if f"{norm}.md" in vault.rel_paths:
            return f"{norm}.md"
        matched = _resolve_embed_exact(target, vault)
        if matched is not None:
            return matched

    # Phase 2: unique case-insensitive fallback
    if "/" not in norm:
        return _resolve_embed_lower(target, vault)
    cand_rel = wiki.rel_no_ext_lower.get(norm_lower)
    if cand_rel is not None and vault.rel_paths_lower.get(cand_rel.lower()) is not None:
        return cand_rel
    if f"{norm_lower}.md" in vault.rel_paths_lower:
        return vault.rel_paths_lower[f"{norm_lower}.md"]
    return _resolve_embed_lower(target, vault)


def check_links_and_orphans(root: Path, pages: list[WikiPage]) -> list[CheckResult]:
    """Check dead wikilinks/embeds (Obsidian rules) and orphan pages."""
    wiki_dir = root / WIKI_DIR
    all_wiki_md = (
        [
            p
            for p in sorted(wiki_dir.rglob("*.md"))
            if not is_ignored_vault_path(p.relative_to(wiki_dir))
        ]
        if wiki_dir.is_dir()
        else []
    )
    wiki_index = _build_wiki_index(root, wiki_dir, all_wiki_md)
    vault_index = _build_vault_file_index(root)

    alias_to_owner: dict[str, str] = {}
    inbound: dict[str, int] = {p.rel_path: 0 for p in pages}
    for page in pages:
        for alias in as_str_list(page.data.get("aliases"), allow_none=True) or []:
            if alias.strip():
                alias_to_owner[alias.strip().lower()] = page.stem

    dead_links: list[str] = []
    total_checked = 0

    def scan_text(source_rel: str, text: str, count_inbound: bool) -> None:
        nonlocal total_checked
        cleaned = strip_inline_code(strip_fences(text))
        for match in WIKILINK_OR_EMBED_RE.finditer(cleaned):
            is_embed, raw_inner = match.group(1) == "!", match.group(2)
            inner = raw_inner.replace("\\|", "|")
            total_checked += 1
            if is_embed:
                matched_rel = _resolve_embed(inner, vault_index)
                if matched_rel is None:
                    dead_links.append(f"{source_rel}: dead embed ![[{raw_inner}]]")
                elif count_inbound and matched_rel in inbound and matched_rel != source_rel:
                    inbound[matched_rel] += 1
            else:
                matched_rel = _resolve_wikilink(inner, wiki_index, vault_index)
                if matched_rel is None:
                    base = _normalize_link_target(inner)
                    owner = alias_to_owner.get(base.lower())
                    hint = f" (alias of [[{owner}]]; use [[{owner}|{base}]])" if owner else ""
                    dead_links.append(f"{source_rel}: dead link [[{raw_inner}]]{hint}")
                elif count_inbound and matched_rel in inbound and matched_rel != source_rel:
                    inbound[matched_rel] += 1

    for page in pages:
        scan_text(page.rel_path, page.body, count_inbound=True)
        for item in as_str_list(page.data.get("related"), allow_none=True) or []:
            scan_text(page.rel_path, item, count_inbound=True)

    for nav in SKIP_WIKI_FILES:
        nav_path = wiki_dir / nav
        if nav_path.is_file():
            scan_text(f"{WIKI_DIR}/{nav}", nav_path.read_text(encoding="utf-8"), count_inbound=False)

    orphans = sorted(p.stem for p in pages if inbound[p.rel_path] == 0)
    return [
        CheckResult("links", "FAIL", f"{len(dead_links)} dead link/embed(s)", dead_links)
        if dead_links
        else CheckResult("links", "PASS", f"0 dead links ({total_checked} checked)"),
        CheckResult("orphans", "WARN", f"{len(orphans)} orphan page(s)", orphans)
        if orphans
        else CheckResult("orphans", "PASS", f"no orphan pages ({len(pages)} checked)"),
    ]


def check_manifest_and_log(root: Path) -> list[CheckResult]:
    """Reconcile 01-raw/.manifest.json (with SHA256) and 02-wiki/log.md (with ordering)."""
    manifest, err = load_manifest(root)
    if err is not None or manifest is None:
        return [CheckResult("manifest", "FAIL", err or "manifest load failed")]

    raw_root = (root / RAW_DIR).resolve()
    scan_errors: list[str] = []
    valid_raw_paths, invalid_raw_paths = iter_raw_files(root, errors=scan_errors)
    raw_files = {p.relative_to(root).as_posix() for p in valid_raw_paths}
    problems: list[str] = list(scan_errors)
    seen_paths: set[str] = set()
    seen_hashes: dict[str, str] = {}
    logged_required: list[tuple[str, str]] = []

    for inv_path in invalid_raw_paths:
        rel = inv_path.relative_to(root).as_posix()
        if inv_path.is_symlink():
            problems.append(f"symlink is forbidden under {RAW_PREFIX}: {rel}")
        else:
            problems.append(
                f"invalid raw file path {rel}: only {RAW_PREFIX}<file>, {RAW_PREFIX}YYYY/<file>, "
                f"or {RAW_PREFIX}YYYY/MM/<file> (.md/.pdf) are allowed (no topic subdirectories)"
            )

    for idx, entry in enumerate(manifest):
        if not isinstance(entry, dict):
            problems.append(f"entry {idx} is not an object")
            continue
        src, status, digest = entry.get("source_path"), entry.get("status"), entry.get("hash")
        if not isinstance(src, str) or not src.startswith(RAW_PREFIX):
            problems.append(f"entry {idx}: invalid source_path {src!r}")
            continue
        if not is_valid_raw_source_path(src):
            problems.append(
                f"{src}: manifest only tracks {RAW_PREFIX}<file>, {RAW_PREFIX}YYYY/<file>, "
                f"or {RAW_PREFIX}YYYY/MM/<file> (.md/.pdf)"
            )
            continue
        if has_raw_symlink_component(root, src):
            problems.append(f"{src}: symlink is forbidden under {RAW_PREFIX}")
            continue
        if src in seen_paths:
            problems.append(f"duplicate source_path in manifest: {src}")
        seen_paths.add(src)
        if status not in MANIFEST_STATUSES:
            problems.append(f"{src}: invalid status {status!r}")
        if status in ("ingested", "no_material"):
            logged_required.append((src, str(status)))

        target = (root / src).resolve()
        if not target.is_relative_to(raw_root) or not target.is_file():
            problems.append(f"manifest references missing file: {src}")
        elif not isinstance(digest, str) or not SHA256_RE.match(digest):
            problems.append(f"{src}: hash must be 64 lowercase hex chars")
        else:
            if digest in seen_hashes:
                problems.append(f"duplicate hash in {seen_hashes[digest]} and {src}")
            seen_hashes[digest] = src
            if sha256_file(target) != digest:
                problems.append(f"{src}: SHA256 mismatch (file modified after archival)")

    basename_owners: dict[str, list[str]] = {}
    for rel in sorted(raw_files | seen_paths):
        basename_owners.setdefault(rel.rsplit("/", 1)[-1].lower(), []).append(rel)
    for key, paths in sorted(basename_owners.items()):
        if len(paths) > 1:
            problems.append(
                f"duplicate raw basename (case-insensitive) {key!r}: {', '.join(paths)}"
            )

    for orphan_raw in sorted(raw_files - seen_paths):
        problems.append(f"{RAW_PREFIX} file not registered in manifest: {orphan_raw}")

    results = [
        CheckResult("manifest", "FAIL", f"{len(problems)} manifest issue(s)", problems)
        if problems
        else CheckResult("manifest", "PASS", f"{len(manifest)} manifest entry(ies) reconciled with SHA256")
    ]
    results.extend(_check_log(root, logged_required))
    return results


def _check_log(root: Path, logged_required: list[tuple[str, str]]) -> list[CheckResult]:
    log_path = root / LOG_REL_PATH
    if not log_path.is_file():
        return [CheckResult("log", "FAIL", f"{LOG_REL_PATH} not found")]

    log_text = strip_fences(log_path.read_text(encoding="utf-8"))
    dates: list[str] = []
    order_problems: list[str] = []
    logged_raws: set[str] = set()
    logged_no_material: set[str] = set()
    in_ingest_entry = False

    for lineno, line in enumerate(log_text.splitlines(), start=1):
        nm = LOG_NO_MATERIAL_RE.match(line)
        if nm:
            cleaned = nm.group(1).strip("`,;.")
            logged_no_material.add(cleaned)
            logged_raws.add(cleaned)

        hm = LOG_HEADING_RE.match(line)
        if hm:
            date_str, op, rest = hm.group(1), hm.group(2), hm.group(3)
            if is_valid_iso_date(date_str):
                dates.append(date_str)
            else:
                order_problems.append(f"line {lineno}: invalid calendar date {date_str!r}")
            in_ingest_entry = op == "ingest"
            if in_ingest_entry:
                for token in rest.replace(",", " ").split():
                    cleaned = token.strip("`,;.:")
                    if cleaned.startswith(RAW_PREFIX):
                        logged_raws.add(cleaned)
            continue

        any_hm = LOG_ANY_DATED_HEADING_RE.match(line)
        if any_hm:
            date_str = any_hm.group(1)
            if is_valid_iso_date(date_str):
                dates.append(date_str)
            else:
                order_problems.append(f"line {lineno}: invalid calendar date {date_str!r}")
            in_ingest_entry = False
            continue

        if in_ingest_entry:
            rm = LOG_RAW_LINE_RE.match(line.strip())
            if rm:
                for token in rm.group(1).replace(",", " ").split():
                    cleaned = token.strip("`,;.")
                    if cleaned.startswith(RAW_PREFIX):
                        logged_raws.add(cleaned)

    if dates != sorted(dates):
        order_problems.append(f"{LOG_REL_PATH} entries are not in non-decreasing chronological order")

    reconcile_problems: list[str] = []
    for src, status in logged_required:
        if status == "no_material" and src not in logged_no_material and src not in logged_raws:
            reconcile_problems.append(f"no_material manifest entry missing from log.md: {src}")
        elif status == "ingested" and src not in logged_raws:
            reconcile_problems.append(f"ingested manifest entry missing '- Raw: {src}' in log.md")

    return [
        CheckResult("log-reconcile", "FAIL", f"{len(reconcile_problems)} log mismatch(es)", reconcile_problems)
        if reconcile_problems
        else CheckResult("log-reconcile", "PASS", f"{len(logged_required)} manifest entry(ies) logged"),
        CheckResult("log-order", "FAIL", f"{len(order_problems)} log ordering issue(s)", order_problems)
        if order_problems
        else CheckResult("log-order", "PASS", f"{len(dates)} dated log entry(ies) in order"),
    ]


def check_index_and_inbox(root: Path, pages: list[WikiPage]) -> list[CheckResult]:
    """Check 02-wiki/index.md bidirectional sync and 00-inbox/ pending files hint."""
    results: list[CheckResult] = []
    index_path = root / INDEX_REL_PATH

    if not index_path.is_file():
        results.append(CheckResult("index", "FAIL", f"{INDEX_REL_PATH} not found"))
    else:
        index_text = strip_fences(index_path.read_text(encoding="utf-8"))
        headings: list[str] = []
        current_section: str | None = None
        listed: dict[str, list[str]] = {}
        problems: list[str] = []

        for line in index_text.splitlines():
            h2 = INDEX_H2_RE.match(line.strip())
            if h2:
                title = h2.group(1).strip()
                headings.append(title)
                current_section = title if title in INDEX_SECTIONS else None
                continue
            em = INDEX_ENTRY_RE.match(line.strip())
            if em and current_section is not None:
                listed.setdefault(em.group(1).strip(), []).append(current_section)

        if tuple(headings) != INDEX_SECTIONS:
            problems.append(
                f"index.md H2 sections {headings!r} must exactly match {list(INDEX_SECTIONS)!r}"
            )

        page_by_stem = {p.stem: p for p in pages}
        for stem, sections in sorted(listed.items()):
            if len(sections) > 1:
                problems.append(f"index.md lists [[{stem}]] multiple times ({sections})")
            if stem not in page_by_stem:
                problems.append(f"index.md lists nonexistent page [[{stem}]]")
            else:
                page = page_by_stem[stem]
                raw_type = page.data.get("type")
                page_type = raw_type if isinstance(raw_type, str) else DIR_TO_TYPE.get(page.subdir or "")
                expected = TYPE_TO_INDEX_SECTION.get(page_type or "")
                if expected and sections[0] != expected:
                    problems.append(
                        f"index.md lists [[{stem}]] under '## {sections[0]}' (expected '## {expected}')"
                    )
        for page in pages:
            if page.stem not in listed:
                problems.append(f"page {page.rel_path} is missing from {INDEX_REL_PATH}")

        results.append(
            CheckResult("index", "FAIL", f"{len(problems)} index sync issue(s)", problems)
            if problems
            else CheckResult("index", "PASS", f"index.md synced with {len(pages)} page(s)")
        )

    inbox_dir = root / INBOX_DIR
    if inbox_dir.is_dir():
        pending = sorted(
            p.relative_to(root).as_posix()
            for p in inbox_dir.rglob("*")
            if p.is_file() and p.name not in (".gitkeep", ".DS_Store")
        )
        results.append(
            CheckResult("inbox", "WARN", f"{len(pending)} pending file(s) in {INBOX_DIR}/", pending)
            if pending
            else CheckResult("inbox", "PASS", f"{INBOX_DIR}/ has no pending files")
        )
    return results
