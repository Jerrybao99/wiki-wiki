#!/usr/bin/env python3
"""Deterministic structure and reconciliation verifier for LLM Wiki.

Scans only 02-wiki/ and 01-raw/ (03-outputs/ is intentionally not validated).
Exit code: 1 if any FAIL exists, 0 otherwise (including WARN-only).
Final line format: SUMMARY pass=N warn=N fail=N
"""

from __future__ import annotations

import argparse
import datetime as dt
import shlex
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from verify_pages import (  # noqa: E402
    CheckResult,
    check_frontmatter,
    check_page_rules,
    check_structure,
    load_wiki_pages,
)
from verify_reconcile import (  # noqa: E402
    check_index_and_inbox,
    check_links_and_orphans,
    check_manifest_and_log,
)
from wiki_common import (  # noqa: E402
    INDEX_REL_PATH,
    INDEX_SECTIONS,
    LOG_REL_PATH,
    MANIFEST_REL_PATH,
    RAW_DIR,
    REQUIRED_DIRS,
    configure_stdio,
    find_repo_root,
    iter_raw_files,
    python_cmd,
)

LOCAL_LEDGER_TEMPLATES: dict[str, str] = {
    MANIFEST_REL_PATH: "[]\n",
    INDEX_REL_PATH: (
        "# Wiki 索引\n\n"
        "> 按页面类型维护的全库内容索引，由 AI 在入库、沉淀、迁移与体检时同步更新。\n\n"
        + "\n\n".join(f"## {section}" for section in INDEX_SECTIONS)
        + "\n"
    ),
    LOG_REL_PATH: (
        "# Wiki 操作日志\n\n"
        "> 追加式记录（最旧在上、最新在下），所有操作（`ingest` / `query` / `lint` / `migrate` / `output`）均按时间顺序追加至文件末尾。\n"
        "> 标题行约定：`## [YYYY-MM-DD] <操作类型> | <摘要>`（格式规范以 `scripts/wiki_common.py` 为准）。\n"
    ),
}


def init_local_ledgers(root: Path) -> list[str]:
    """Create missing skeleton dirs and empty local ledger files without overwriting existing files."""
    for rel_dir in REQUIRED_DIRS:
        (root / rel_dir).mkdir(parents=True, exist_ok=True)
    created: list[str] = []
    for rel_path, content in LOCAL_LEDGER_TEMPLATES.items():
        target = root / rel_path
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
            created.append(rel_path)
    return created


def run_all_checks(root: Path, today: dt.date | None = None) -> list[CheckResult]:
    """Run all verification checks against root and return results in order."""
    ref_date = today or dt.date.today()
    pages = load_wiki_pages(root)
    results: list[CheckResult] = [check_structure(root)]
    results.extend(check_frontmatter(root, pages))
    results.extend(check_links_and_orphans(root, pages))
    results.extend(check_page_rules(pages, ref_date))
    results.extend(check_manifest_and_log(root))
    results.extend(check_index_and_inbox(root, pages))
    return results


def format_report(results: list[CheckResult]) -> tuple[str, int, int, int]:
    """Format human-readable verification output and return (text, pass, warn, fail)."""
    lines: list[str] = []
    n_pass = n_warn = n_fail = 0
    for res in results:
        if res.status == "PASS":
            n_pass += 1
        elif res.status == "WARN":
            n_warn += 1
        else:
            n_fail += 1
        lines.append(f"[{res.status}] {res.name}: {res.summary}")
        lines.extend(f"  - {detail}" for detail in res.details)
    lines.append(f"SUMMARY pass={n_pass} warn={n_warn} fail={n_fail}")
    return "\n".join(lines), n_pass, n_warn, n_fail


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Verify LLM Wiki structure, frontmatter, links, manifest, index, and log."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repository root directory (defaults to parent of scripts/).",
    )
    parser.add_argument(
        "--today",
        type=str,
        default=None,
        help="Override reference date (YYYY-MM-DD) for stub-rot age checks.",
    )
    parser.add_argument(
        "--init",
        action="store_true",
        help="Initialize missing empty local ledger files (.manifest.json, index.md, log.md) before checking.",
    )
    return parser


def _quote_shell_arg(value: str, platform: str) -> str:
    if platform == "win32":
        return "'" + value.replace("'", "''") + "'"
    return shlex.quote(value)


def _format_init_hint(
    root: Path, root_arg: Path | None, platform: str | None = None
) -> str:
    plat = sys.platform if platform is None else platform
    script_ref = "scripts/verify_wiki.py"
    target_root = root_arg
    if target_root is None:
        try:
            if Path.cwd().resolve() != root:
                target_root = root
                script_ref = _quote_shell_arg(str(Path(__file__).resolve()), plat)
        except OSError:
            pass
    cmd = f"{python_cmd(plat)} {script_ref} --init"
    if target_root is not None:
        cmd += f" --root {_quote_shell_arg(str(target_root), plat)}"
    return cmd


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = build_parser().parse_args(argv)
    root = find_repo_root(args.root)
    if args.init:
        created = init_local_ledgers(root)
        for rel in created:
            print(f"[INIT] created {rel}")
    today = dt.date.fromisoformat(args.today) if args.today else None
    results = run_all_checks(root, today=today)
    report, _, _, n_fail = format_report(results)
    print(report)
    if not args.init and n_fail > 0:
        missing_ledgers = [p for p in LOCAL_LEDGER_TEMPLATES if not (root / p).is_file()]
        if missing_ledgers:
            hint_cmd = _format_init_hint(root, args.root)
            scan_errors: list[str] = []
            raw_valid, raw_invalid = iter_raw_files(root, errors=scan_errors)
            raw_count = len(raw_valid) + len(raw_invalid)
            if MANIFEST_REL_PATH in missing_ledgers and (scan_errors or raw_count):
                if scan_errors:
                    print(
                        f"Hint: {MANIFEST_REL_PATH} is missing and {RAW_DIR}/ scan was incomplete "
                        f"({'; '.join(scan_errors)}). Fix permissions or filesystem errors first "
                        "and restore the original manifest; do not overwrite it with --init.",
                        file=sys.stderr,
                    )
                else:
                    print(
                        f"Hint: {MANIFEST_REL_PATH} is missing but {RAW_DIR}/ already holds "
                        f"{raw_count} archived file(s). Restore the original manifest from your "
                        "backup or other device; do not recreate it with --init, which only writes an "
                        "empty list.",
                        file=sys.stderr,
                    )
                other_missing = [p for p in missing_ledgers if p != MANIFEST_REL_PATH]
                if other_missing:
                    print(
                        f"Hint: after restoring the manifest, run '{hint_cmd}' to create the "
                        f"remaining missing file(s): {', '.join(other_missing)}.",
                        file=sys.stderr,
                    )
            else:
                print(
                    f"Hint: missing local ledger file(s). Run '{hint_cmd}' to initialize them.",
                    file=sys.stderr,
                )
    return 1 if n_fail > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
