#!/usr/bin/env python3
"""Mechanical Markdown style checker for LLM Wiki (.agents/style.md).

Report-only; never modifies files. Exit code is always 0.
Scans 02-wiki/ content pages by default (skipping 01-raw/, 00-inbox/, index.md, log.md,
status: archived, and status: superseded). Explicitly passed 03-outputs/*.md files
or --include-outputs are also checked (with marp: true exemptions applied).
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from wiki_common import (  # noqa: E402
    CALLOUT_OPEN_RE,
    FENCE_OPEN_RE,
    INBOX_DIR,
    OUTPUTS_DIR,
    RAW_DIR,
    SKIP_WIKI_FILES,
    WIKI_DIR,
    configure_stdio,
    fence_opener,
    find_repo_root,
    is_fence_closer,
    is_ignored_vault_path,
    iter_wiki_content_pages,
    parse_yaml_frontmatter,
    split_frontmatter,
    strip_inline_code,
)

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
COVERAGE_SUFFIX_RE = re.compile(
    r"\s*\[coverage:\s*(?:high|medium|low)\]\s*$", re.IGNORECASE
)
HR_RE = re.compile(r"^\s*---\s*$")
LIST_ITEM_RE = re.compile(r"^([ \t]*)(?:[-*+]|\d+\.)\s+")
PAGE_WIKILINK_RE = re.compile(r"(?<!\!)\[\[([^\]\n]+)\]\]")
TABLE_SEP_CELL_RE = re.compile(r"^:?-+:?$")
QUOTE_LINE_RE = re.compile(r"^\s*>\s?(.*)$")
QUOTE_BLOCK_ELEM_RE = re.compile(
    r"^(?:[-*+]\s|\d+\.\s|\||`{3,}|~{3,}|#{1,6}\s|---\s*$|>\s?)"
)

EXEMPT_STATUSES: frozenset[str] = frozenset({"archived", "superseded"})
MAX_HEADING_DEPTH = 3
MAX_HEADING_LEN = 20
MAX_HR_COUNT = 3
MAX_LIST_DEPTH = 2


@dataclass(frozen=True)
class StyleIssue:
    line: int
    rule: str
    message: str

    def format(self) -> str:
        return f"L{self.line} [{self.rule}] {self.message}"


@dataclass
class FileStyleResult:
    rel_path: str
    bucket: str  # "unreviewed" (reviewed is False) | "reviewed" (non-False) | "outputs" | "other"
    skipped_reason: str | None = None
    issues: list[StyleIssue] = field(default_factory=list)


def _is_table_separator(line: str) -> list[str] | None:
    """Return stripped cells if line is a GFM table delimiter row, else None."""
    stripped = line.strip()
    if "|" not in stripped or "-" not in stripped:
        return None
    inner = stripped
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|"):
        inner = inner[:-1]
    cells = [c.strip() for c in inner.split("|")]
    if not cells or not all(TABLE_SEP_CELL_RE.match(c) and "-" in c for c in cells):
        return None
    return cells


def _visual_indent(indent: str) -> int:
    return indent.count("\t") * 4 + indent.count(" ")


def _check_blockquote_group(
    group: list[tuple[int, str]], issues: list[StyleIssue]
) -> None:
    """Check multi-line blockquote/Callout prose lines for trailing two spaces."""
    prose_run: list[tuple[int, str]] = []

    def flush_run() -> None:
        if len(prose_run) >= 2:
            for ln_no, raw_ln in prose_run[:-1]:
                if not raw_ln.endswith("  "):
                    issues.append(
                        StyleIssue(
                            ln_no,
                            "blockquote-hard-break",
                            "多行引用/Callout 非末尾正文行缺少行末 2 个空格",
                        )
                    )
        prose_run.clear()

    for ln_no, raw_ln in group:
        if CALLOUT_OPEN_RE.match(raw_ln.strip()):
            flush_run()
            continue
        match = QUOTE_LINE_RE.match(raw_ln)
        content = match.group(1) if match else ""
        if not content.strip() or QUOTE_BLOCK_ELEM_RE.match(content.lstrip()):
            flush_run()
            continue
        prose_run.append((ln_no, raw_ln))

    flush_run()


def _classify_path(path: Path, root: Path, data: dict[str, Any]) -> tuple[str, str | None]:
    """Return (bucket, exempt_reason)."""
    resolved = path.resolve()
    try:
        rel = resolved.relative_to(root)
    except ValueError:
        return "other", None

    parts = rel.parts
    if not parts:
        return "other", None
    top = parts[0]
    if top in (RAW_DIR, INBOX_DIR):
        return "other", f"{top}/ exempt"
    if top == WIKI_DIR:
        wiki_rel = rel.relative_to(WIKI_DIR).as_posix()
        if wiki_rel in SKIP_WIKI_FILES:
            return "other", f"{WIKI_DIR}/{wiki_rel} exempt"
        status = data.get("status")
        if isinstance(status, str) and status in EXEMPT_STATUSES:
            return "other", f"status={status} exempt"
        bucket = "unreviewed" if data.get("reviewed") is False else "reviewed"
        return bucket, None
    if top == OUTPUTS_DIR:
        return "outputs", None
    return "other", None


def check_file(path: Path, root: Path) -> FileStyleResult:
    """Run mechanical .agents/style.md checks on a single Markdown file."""
    try:
        rel_path = path.resolve().relative_to(root).as_posix()
    except ValueError:
        rel_path = str(path)

    text = path.read_text(encoding="utf-8")
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    fm_block, body, fm_err = split_frontmatter(normalized)

    data: dict[str, Any] = {}
    if fm_block is not None and fm_err is None:
        data, _ = parse_yaml_frontmatter(fm_block)

    bucket, exempt_reason = _classify_path(path, root, data)
    if exempt_reason is not None:
        return FileStyleResult(rel_path, bucket, skipped_reason=exempt_reason)

    is_wiki = bucket in ("unreviewed", "reviewed")
    is_marp = bucket == "outputs" and data.get("marp") is True

    issues: list[StyleIssue] = []

    # 1. Trailing newline
    if normalized and not normalized.endswith("\n"):
        total_lines = len(normalized.split("\n"))
        issues.append(StyleIssue(total_lines, "trailing-newline", "文件末尾缺少换行符 \\n"))

    # Compute 1-based line number of body_lines[0]
    all_lines = normalized.split("\n")
    body_lines = body.split("\n")
    body_start_line = len(all_lines) - len(body_lines) + 1
    # Drop the single empty sentinel element after final '\n' for line iteration
    if normalized.endswith("\n") and body_lines and body_lines[-1] == "":
        body_lines = body_lines[:-1]

    # 2. Exactly 1 blank line after closing frontmatter '---'
    if fm_block is not None and any(ln.strip() for ln in body_lines):
        if len(body_lines) < 2 or body_lines[0].strip() != "" or body_lines[1].strip() == "":
            issues.append(
                StyleIssue(
                    body_start_line,
                    "frontmatter-blank-line",
                    "Frontmatter 结束符 --- 与首行正文之间应恰好空 1 行",
                )
            )

    fence_char: str | None = None
    fence_len = 0
    h1_count = 0
    hr_count = 0
    indent_stack: list[int] = []
    quote_group: list[tuple[int, str]] = []

    def flush_quotes() -> None:
        if quote_group:
            _check_blockquote_group(quote_group, issues)
            quote_group.clear()

    for idx, line in enumerate(body_lines):
        ln_no = body_start_line + idx

        # Inside fenced code block
        if fence_char is not None:
            if is_fence_closer(line, fence_char, fence_len):
                fence_char = None
                fence_len = 0
            continue

        # Opening fenced code block
        opener = fence_opener(line)
        if opener is not None:
            flush_quotes()
            indent_stack.clear()
            fence_char, fence_len = opener
            match = FENCE_OPEN_RE.match(line)
            info = match.group(2).strip() if match else ""
            if not info:
                issues.append(StyleIssue(ln_no, "fence-no-lang", "代码块缺少语言标识"))
            continue

        # Blockquotes & Callouts
        if line.lstrip().startswith(">"):
            indent_stack.clear()
            quote_group.append((ln_no, line))
        else:
            flush_quotes()

        # Headings
        h_match = HEADING_RE.match(line)
        if h_match:
            indent_stack.clear()
            level = len(h_match.group(1))
            raw_title = h_match.group(2)
            clean_title = COVERAGE_SUFFIX_RE.sub("", raw_title).rstrip("#").strip()

            if level == 1:
                h1_count += 1
                if h1_count > 1 and not is_marp:
                    issues.append(StyleIssue(ln_no, "h1-count", "全文一级标题 # 超过 1 个"))
            if level > MAX_HEADING_DEPTH:
                issues.append(
                    StyleIssue(ln_no, "heading-depth", f"标题层级超过 ###（当前为 {'#' * level}）")
                )
            if clean_title.endswith(("。", ".")):
                issues.append(
                    StyleIssue(ln_no, "heading-trailing-period", f"标题结尾不应加句号：{clean_title}")
                )
            if len(clean_title) > MAX_HEADING_LEN:
                if level >= 2 or (level == 1 and not is_wiki and not is_marp):
                    issues.append(
                        StyleIssue(
                            ln_no,
                            "heading-length",
                            f"标题正文超过 {MAX_HEADING_LEN} 字（{len(clean_title)} 字）：{clean_title}",
                        )
                    )
            continue

        # Horizontal rules '---'
        if HR_RE.match(line):
            indent_stack.clear()
            hr_count += 1
            if idx > 0 and body_lines[idx - 1].strip() != "":
                issues.append(
                    StyleIssue(
                        ln_no,
                        "hr-missing-blank-before",
                        "正文分隔线 --- 前缺少空行（可能误解析为二级标题）",
                    )
                )
            continue

        # Table alignment separator row
        if idx > 0 and "|" in body_lines[idx - 1]:
            sep_cells = _is_table_separator(line)
            if sep_cells is not None:
                indent_stack.clear()
                if any(not (c.startswith(":") or c.endswith(":")) for c in sep_cells):
                    issues.append(
                        StyleIssue(
                            ln_no,
                            "table-alignment",
                            "表格分隔行未显式声明列对齐（应使用 :-- / :--: / --:）",
                        )
                    )
                continue

        # List items (indentation & nesting depth)
        list_match = LIST_ITEM_RE.match(line)
        if list_match:
            indent = list_match.group(1)
            if indent and " " in indent:
                issues.append(
                    StyleIssue(
                        ln_no,
                        "list-indent-style",
                        "嵌套列表应使用硬 Tab（\\t）缩进，不应使用或混用空格",
                    )
                )
            width = _visual_indent(indent)
            while indent_stack and indent_stack[-1] > width:
                indent_stack.pop()
            if not indent_stack or indent_stack[-1] < width:
                indent_stack.append(width)
            if len(indent_stack) > MAX_LIST_DEPTH:
                issues.append(
                    StyleIssue(
                        ln_no,
                        "list-depth",
                        f"列表嵌套超过 {MAX_LIST_DEPTH} 级（当前第 {len(indent_stack)} 级）",
                    )
                )
        elif line.strip() != "" and not line.startswith((" ", "\t")):
            indent_stack.clear()

        # Internal page wikilink '#section' anchor check (skip inline code & ![[...]] embeds)
        clean_line = strip_inline_code(line)
        for wl_match in PAGE_WIKILINK_RE.finditer(clean_line):
            inner = wl_match.group(1)
            target = re.split(r"\\?\|", inner, maxsplit=1)[0].strip()
            if "#" in target:
                issues.append(
                    StyleIssue(
                        ln_no,
                        "wikilink-section-anchor",
                        f"站内链接不应包含 #小节 锚点：[[{inner}]]",
                    )
                )

    flush_quotes()

    if hr_count > MAX_HR_COUNT and not is_marp:
        issues.append(
            StyleIssue(
                body_start_line,
                "hr-count",
                f"正文分隔线 --- 共 {hr_count} 处，超过上限 {MAX_HR_COUNT} 处",
            )
        )

    return FileStyleResult(rel_path, bucket, issues=issues)


def iter_output_markdown_files(root: Path) -> list[Path]:
    """Return sorted visible 03-outputs/**/*.md paths."""
    outputs_dir = root / OUTPUTS_DIR
    if not outputs_dir.is_dir():
        return []
    files: list[Path] = []
    for path in sorted(outputs_dir.rglob("*.md")):
        rel = path.relative_to(outputs_dir)
        if is_ignored_vault_path(rel):
            continue
        files.append(path)
    return files


def _render_bucket(heading: str, items: list[FileStyleResult]) -> tuple[list[str], int]:
    lines = [heading]
    count = 0
    for res in items:
        if res.issues:
            lines.append(f"\n{res.rel_path}")
            lines.extend(f"- {issue.format()}" for issue in res.issues)
            count += len(res.issues)
    if count == 0:
        lines.append("(none)")
    return lines, count


def format_report(results: list[FileStyleResult]) -> str:
    unreviewed = [r for r in results if r.skipped_reason is None and r.bucket == "unreviewed"]
    reviewed = [r for r in results if r.skipped_reason is None and r.bucket == "reviewed"]
    outputs = [r for r in results if r.skipped_reason is None and r.bucket == "outputs"]
    other = [r for r in results if r.skipped_reason is None and r.bucket == "other"]
    skipped = [r for r in results if r.skipped_reason is not None]

    parts: list[str] = ["# Style check (.agents/style.md)", ""]
    u_lines, n_u = _render_bucket("## Unreviewed wiki pages (A 类可自动修复)", unreviewed)
    parts.extend(u_lines)

    r_lines, n_r = _render_bucket("\n## Reviewed wiki pages (reviewed 不为 false，须确认后再动)", reviewed)
    parts.extend(r_lines)

    n_o = 0
    if outputs:
        o_lines, n_o = _render_bucket("\n## Outputs pages (仅新建时参考，历史快照不回改)", outputs)
        parts.extend(o_lines)

    n_x = 0
    if other:
        x_lines, n_x = _render_bucket("\n## Other Markdown files", other)
        parts.extend(x_lines)

    checked_files = len(results) - len(skipped)
    total_issues = n_u + n_r + n_o + n_x
    parts.append(
        f"\n## Summary\n"
        f"{checked_files} file(s) checked, {len(skipped)} exempt file(s) skipped; "
        f"{total_issues} mechanical issue(s) "
        f"({n_u} unreviewed wiki, {n_r} reviewed wiki, {n_o + n_x} other)"
    )
    return "\n".join(parts)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Mechanical Markdown style check against .agents/style.md (report-only, always exits 0)."
    )
    parser.add_argument("--root", type=Path, default=None, help="Repository root directory.")
    parser.add_argument(
        "--include-outputs",
        action="store_true",
        help=f"Also scan {OUTPUTS_DIR}/**/*.md when no explicit paths are given.",
    )
    parser.add_argument("files", nargs="*", help="Optional Markdown paths relative to --root.")
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = build_parser().parse_args(argv)
    root = find_repo_root(args.root)

    targets: list[Path] = []
    if args.files:
        for arg in args.files:
            path = Path(arg) if Path(arg).is_absolute() else root / arg
            if not path.is_file():
                print(f"warning: file not found: {arg}", file=sys.stderr)
                continue
            targets.append(path)
    else:
        targets = iter_wiki_content_pages(root)
        if args.include_outputs:
            targets.extend(iter_output_markdown_files(root))

    results = [check_file(path, root) for path in targets]
    print(format_report(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
