#!/usr/bin/env python3
"""Mechanical evidence checker for LLM Wiki.

Adapted from Astro-Han/karpathy-llm-wiki (Copyright (c) 2026 Yuhan Lei,
MIT License; see THIRD_PARTY_NOTICES.md).

Report-only; never modifies files. Exit code is always 0. Sweeps:
1. Fidelity suspects — candidate numbers (4+ digits, decimals, commas, or K/M/B/%
   suffixes), ISO dates, and direct quotes meeting length thresholds (8+ chars for
   CJK, 15+ for non-CJK) verified verbatim against referenced 01-raw/*.md files.
2. Evidence errors — missing/empty sources (skipped when sources is empty on
   type='overview', or when sources is missing/empty/malformed on
   status='archived'; structural validity including 01-raw/ top-level and
   YYYY/ or YYYY/MM/ time-bucket layout is enforced by verify_wiki.py),
   unresolvable source paths, or source paths escaping 01-raw/.
3. PDF manual review — referenced 01-raw/*.pdf files requiring human review
   (still reported even on status='archived' pages).
4. Unreferenced raw files — 01-raw/**/*.md and 01-raw/**/*.pdf (recursively
   scanned via iter_raw_files, excluding 01-raw/assets/ and dot-prefixed entries)
   not referenced by any wiki page and not marked no_material in the current
   manifest (falling back to log.md only for paths not covered by the manifest).
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from wiki_common import (  # noqa: E402
    CALLOUT_OPEN_RE,
    LOG_NO_MATERIAL_RE,
    LOG_REL_PATH,
    RAW_ALLOWED_EXTENSIONS,
    RAW_DIR,
    RAW_PREFIX,
    SKIP_WIKI_FILES,
    WIKI_DIR,
    configure_stdio,
    find_repo_root,
    iter_raw_files,
    iter_wiki_content_pages,
    load_manifest,
    parse_yaml_frontmatter,
    split_frontmatter,
    strip_fences,
    strip_inline_code,
    strip_translation_blocks,
)

NUMBER_TOKEN_RE = re.compile(
    r"(?:\d{1,3}(?:,\d{3})+(?:\.\d+)*(?:\s*[KMB%](?![A-Za-z]))?"
    r"|\d+(?:\.\d+)*(?:\s*[KMB%](?![A-Za-z]))?)(?![A-Za-z])"
)
SUFFIX_RE = re.compile(r"[KMB%]$")
DATE_RE = re.compile(r"\d{4}-\d{2}(?:-\d{2})?")
QUOTE_RES = (
    re.compile(r'"([^"\n]*)"'),
    re.compile(r"“([^”\n]*)”"),
    re.compile(r"「([^」\n]*)」"),
    re.compile(r"『([^』\n]*)』"),
)
CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")
STATUS_LINE_RE = re.compile(r"^>\s*\*\*Status:")
EMBED_RE = re.compile(r"!\[\[[^\]\n]*\]\]")
WIKILINK_RE = re.compile(r"\[\[[^\]\n]*\]\]")
MD_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")
WS_RE = re.compile(r"\s+")
BLOCKQUOTE_PREFIX_RE = re.compile(r"(?m)^\s*>+\s?")
PROVENANCE_TAG_RE = re.compile(
    r"(?:\s*\[(?:extracted|inferred|ambiguous|disputed)\])+\s*$", re.IGNORECASE
)
OUTER_QUOTE_PAIRS: tuple[tuple[str, str], ...] = (
    ('"', '"'),
    ("“", "”"),
    ("「", "」"),
    ("『", "』"),
)

CJK_QUOTE_MIN_LEN = 8
ASCII_QUOTE_MIN_LEN = 15


@dataclass(frozen=True)
class Candidate:
    kind: str
    value: str


@dataclass
class ArticleCheckResult:
    suspects: list[str]
    errors: list[str]
    pdf_manual: list[str]


def normalize(text: str) -> str:
    return WS_RE.sub(" ", text).strip()


def clean_blockquote_quote(text: str) -> str:
    """Strip trailing provenance tags and a single enclosing quote pair from a blockquote."""
    cleaned = PROVENANCE_TAG_RE.sub("", normalize(text)).strip()
    unwrapped = cleaned.rstrip(".,;:。，；：")
    for open_q, close_q in OUTER_QUOTE_PAIRS:
        if (
            len(unwrapped) >= 2
            and unwrapped.startswith(open_q)
            and unwrapped.endswith(close_q)
            and close_q not in unwrapped[1:-1]
        ):
            return unwrapped[1:-1].strip()
    return cleaned


def has_cjk(text: str) -> bool:
    return CJK_RE.search(text) is not None


def meets_quote_threshold(text: str) -> bool:
    stripped = text.strip()
    return len(stripped) >= (CJK_QUOTE_MIN_LEN if has_cjk(stripped) else ASCII_QUOTE_MIN_LEN)


def strip_noise(text: str) -> str:
    """Strip inline code, Obsidian embeds/wikilinks, and Markdown link targets."""
    text = strip_inline_code(text)
    text = EMBED_RE.sub(" ", text)
    text = WIKILINK_RE.sub(" ", text)
    return MD_LINK_RE.sub(r"\1", text)


def keep_number(token: str) -> bool:
    token = token.strip()
    return bool(SUFFIX_RE.search(token) or "," in token or "." in token or len(token) >= 4)


def extract_numeric_date_candidates(line: str) -> list[Candidate]:
    cleaned = strip_noise(line)
    date_matches = list(DATE_RE.finditer(cleaned))
    candidates = [Candidate("date", m.group(0)) for m in date_matches]
    masked = list(cleaned)
    for match in date_matches:
        masked[match.start() : match.end()] = " " * (match.end() - match.start())
    candidates.extend(
        Candidate("number", m.group(0))
        for m in NUMBER_TOKEN_RE.finditer("".join(masked))
        if keep_number(m.group(0))
    )
    return candidates


def extract_candidates(body_text: str) -> list[Candidate]:
    """Extract factual candidates from Markdown body (frontmatter already stripped)."""
    candidates: list[Candidate] = []
    skip_status = False
    in_callout = False
    blockquote: list[str] = []
    paragraph: list[str] = []

    def flush_blockquote() -> None:
        if blockquote:
            joined = clean_blockquote_quote(" ".join(blockquote))
            if meets_quote_threshold(joined):
                candidates.append(Candidate("quote", joined))
            blockquote.clear()

    def flush_paragraph() -> None:
        if paragraph:
            joined = normalize(" ".join(paragraph))
            for quote_re in QUOTE_RES:
                candidates.extend(
                    Candidate("quote", m.group(1))
                    for m in quote_re.finditer(joined)
                    if meets_quote_threshold(m.group(1))
                )
            paragraph.clear()

    for line in strip_fences(body_text).splitlines():
        stripped = line.strip()
        if STATUS_LINE_RE.match(stripped):
            flush_blockquote()
            flush_paragraph()
            skip_status, in_callout = True, False
            continue
        if skip_status:
            if stripped.startswith(">"):
                continue
            skip_status = False

        if CALLOUT_OPEN_RE.match(stripped):
            flush_blockquote()
            flush_paragraph()
            in_callout = True
            after_marker = CALLOUT_OPEN_RE.sub("", stripped, count=1).strip()
            if after_marker:
                candidates.extend(extract_numeric_date_candidates(after_marker))
            continue
        if in_callout:
            if stripped.startswith(">"):
                candidates.extend(extract_numeric_date_candidates(stripped.lstrip(">").strip()))
                continue
            in_callout = False

        if stripped.startswith(">"):
            flush_paragraph()
            content = strip_noise(stripped.lstrip(">").strip())
            blockquote.append(content)
            candidates.extend(extract_numeric_date_candidates(content))
            continue

        flush_blockquote()
        if not stripped:
            flush_paragraph()
            continue
        cleaned = strip_noise(line)
        candidates.extend(extract_numeric_date_candidates(cleaned))
        paragraph.append(cleaned)

    flush_blockquote()
    flush_paragraph()

    seen: set[Candidate] = set()
    unique: list[Candidate] = []
    for cand in candidates:
        trim_chars = ".,;:()[]。，；：（）" if cand.kind == "quote" else ".,;:()[]"
        normalized_cand = Candidate(cand.kind, normalize(cand.value).strip(trim_chars))
        if normalized_cand.value and normalized_cand not in seen:
            seen.add(normalized_cand)
            unique.append(normalized_cand)
    return unique


def contains(haystack: str, candidate: Candidate) -> bool:
    if candidate.kind == "quote":
        return candidate.value in haystack
    right = r"(?!-\d{2})" if candidate.kind == "date" and len(candidate.value) == 7 else ""
    pattern = r"(?<![\d.,])" + re.escape(candidate.value) + right + r"(?![A-Za-z0-9]|[.,]\d|%)"
    return re.search(pattern, haystack) is not None


def source_content(path: Path) -> str:
    """Read raw Markdown source, stripping ONLY YAML frontmatter and > [!translation] blocks."""
    _, body, _ = split_frontmatter(path.read_text(encoding="utf-8"))
    body = strip_translation_blocks(body)
    body = MD_LINK_RE.sub(r"\1", body)
    return normalize(BLOCKQUOTE_PREFIX_RE.sub("", body))


def parse_article_frontmatter(text: str) -> tuple[dict, str, list[str]]:
    fm_block, body, split_err = split_frontmatter(text)
    if split_err:
        return {}, body, [split_err]
    if fm_block is None:
        return {}, body, []
    data, errs = parse_yaml_frontmatter(fm_block)
    return data, body, errs


def article_sources_of(data: dict) -> list[str] | None:
    if "sources" not in data:
        return None
    raw_val = data["sources"]
    if raw_val is None:
        return []
    if not isinstance(raw_val, list) or not all(isinstance(x, str) for x in raw_val):
        return None
    return [x.strip() for x in raw_val if x.strip()]


def _is_safe_raw_source_rel(src: str) -> bool:
    """Validate POSIX-style relative path under 01-raw/ before touching the filesystem."""
    if not src.startswith(RAW_PREFIX) or "\\" in src or "\x00" in src:
        return False
    rel = src[len(RAW_PREFIX) :]
    parts = rel.split("/")
    return bool(rel) and all(part not in ("", ".", "..") for part in parts)


def check_article(article: Path, root: Path) -> ArticleCheckResult:
    """Check one wiki article against its YAML sources."""
    data, body, fm_errs = parse_article_frontmatter(article.read_text(encoding="utf-8"))
    if fm_errs:
        return ArticleCheckResult([], [f"frontmatter error: {e}" for e in fm_errs], [])

    sources = article_sources_of(data)
    if not sources:
        if data.get("status") == "archived" or (data.get("type") == "overview" and sources == []):
            return ArticleCheckResult([], [], [])
        return ArticleCheckResult([], ["article has no sources field"], [])

    raw_root = (root / RAW_DIR).resolve()
    raw_texts: list[str] = []
    errors: list[str] = []
    pdf_manual: list[str] = []
    for src in sources:
        if not _is_safe_raw_source_rel(src):
            errors.append(f"source path escapes {RAW_PREFIX}: {src}")
            continue
        target = (root / src).resolve()
        if not target.is_relative_to(raw_root):
            errors.append(f"source path escapes {RAW_PREFIX}: {src}")
        elif not target.is_file():
            errors.append(f"unresolvable source path: {src}")
        elif target.suffix.lower() not in RAW_ALLOWED_EXTENSIONS:
            errors.append(f"unsupported source extension (expected .md or .pdf): {src}")
        elif target.suffix.lower() == ".pdf":
            pdf_manual.append(src)
        else:
            try:
                raw_texts.append(source_content(target))
            except (OSError, UnicodeDecodeError) as exc:
                errors.append(f"unreadable UTF-8 source {src}: {exc}")

    suspects = [
        cand.value
        for cand in (extract_candidates(body) if raw_texts else [])
        if not any(contains(raw_text, cand) for raw_text in raw_texts)
    ]
    return ArticleCheckResult(suspects, errors, pdf_manual)


def no_material_paths(root: Path) -> set[str]:
    """Return 01-raw/ paths currently marked no_material, preferring manifest status over log.md."""
    log_paths: set[str] = set()
    log_file = root / LOG_REL_PATH
    if log_file.is_file():
        for line in strip_fences(log_file.read_text(encoding="utf-8")).splitlines():
            match = LOG_NO_MATERIAL_RE.match(line)
            if match:
                log_paths.add(match.group(1).strip("`,;."))

    manifest, err = load_manifest(root)
    if err is not None or manifest is None:
        return log_paths

    manifest_status: dict[str, str] = {}
    for entry in manifest:
        if isinstance(entry, dict):
            src = entry.get("source_path")
            status = entry.get("status")
            if isinstance(src, str) and src.strip() and isinstance(status, str):
                manifest_status[src.strip()] = status

    paths = {src for src, status in manifest_status.items() if status == "no_material"}
    paths.update(p for p in log_paths if p not in manifest_status)
    return paths


def referenced_raws(root: Path) -> set[Path]:
    raw_root = (root / RAW_DIR).resolve()
    referenced: set[Path] = set()
    for article in iter_wiki_content_pages(root):
        data, _, _ = parse_article_frontmatter(article.read_text(encoding="utf-8"))
        for src in article_sources_of(data) or []:
            if not _is_safe_raw_source_rel(src):
                continue
            target = (root / src).resolve()
            if target.is_relative_to(raw_root):
                referenced.add(target)
    return referenced


def unreferenced_raws(root: Path) -> list[str]:
    """Return 01-raw/**/*.md and 01-raw/**/*.pdf paths not cited or disposed.

    Reuses iter_raw_files(root) (skipping 01-raw/assets/, dot-prefixed entries, and symlinks).
    """
    valid_files, invalid_files = iter_raw_files(root)
    referenced, disposed = referenced_raws(root), no_material_paths(root)
    missing: list[str] = []
    for path in sorted(valid_files + invalid_files):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            resolved = path.resolve()
        except (OSError, RuntimeError):
            continue
        rel = path.relative_to(root).as_posix()
        if resolved not in referenced and rel not in disposed:
            missing.append(rel)
    return missing


def _render_grouped(
    heading: str, items: list[tuple[str, list[str]]], leading_blank: bool = False
) -> tuple[list[str], int]:
    lines = [heading]
    count = 0
    for label, entries in items:
        if entries:
            lines.append(f"\n{label}")
            lines.extend(f"- {entry}" for entry in entries)
            count += len(entries)
    if count == 0:
        lines.append("\n(none)" if leading_blank else "(none)")
    return lines, count


def _format_report(
    root: Path, results: dict[Path, ArticleCheckResult], orphans: list[str]
) -> str:
    def label(article: Path) -> str:
        try:
            return article.resolve().relative_to(root).as_posix()
        except ValueError:
            return str(article)

    labeled = [(label(a), r) for a, r in results.items()]
    s_lines, n_s = _render_grouped("## Fidelity suspects", [(l, r.suspects) for l, r in labeled], True)
    e_lines, n_e = _render_grouped("\n## Evidence errors", [(l, r.errors) for l, r in labeled])
    p_lines, n_p = _render_grouped("\n## 无法机械核查（需人工）", [(l, r.pdf_manual) for l, r in labeled])
    o_lines = ["\n## Unreferenced raw files"] + ([f"- {o}" for o in orphans] or ["(none)"])
    summary = (
        f"\n## Summary\n{n_s} fidelity suspect(s), {n_e} evidence error(s), "
        f"{n_p} PDF manual review item(s), {len(orphans)} unreferenced raw file(s)"
    )
    return "\n".join(["# Evidence check", ""] + s_lines + e_lines + p_lines + o_lines + [summary])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Mechanical evidence check for LLM Wiki (report-only, always exits 0)."
    )
    parser.add_argument("--root", type=Path, default=None, help="Repository root directory.")
    parser.add_argument("articles", nargs="*", help="Optional article paths relative to --root.")
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = build_parser().parse_args(argv)
    root = find_repo_root(args.root)
    wiki_dir = root / WIKI_DIR
    if not wiki_dir.is_dir():
        print(f"warning: no {WIKI_DIR}/ directory under {root}", file=sys.stderr)
        print(_format_report(root, {}, unreferenced_raws(root)))
        return 0

    articles: list[Path] = []
    if args.articles:
        for arg in args.articles:
            path = Path(arg) if Path(arg).is_absolute() else root / arg
            try:
                if path.resolve().relative_to(wiki_dir).as_posix() in SKIP_WIKI_FILES:
                    print(f"warning: {arg} is an index/log file, skipping", file=sys.stderr)
                    continue
            except ValueError:
                pass
            if not path.is_file():
                print(f"warning: article not found: {arg}", file=sys.stderr)
                continue
            articles.append(path)
    else:
        articles = iter_wiki_content_pages(root)

    results = {article: check_article(article, root) for article in articles}
    print(_format_report(root, results, unreferenced_raws(root)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
