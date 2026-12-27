#!/usr/bin/env python3
"""Single source of truth for LLM Wiki schema, regexes, and shared helpers.

Pure Python 3.10+ standard library; no third-party dependencies.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from yaml_subset import parse_yaml_frontmatter, split_frontmatter  # noqa: E402

__all__ = [
    "INBOX_DIR",
    "RAW_DIR",
    "WIKI_DIR",
    "OUTPUTS_DIR",
    "RAW_PREFIX",
    "WIKI_PREFIX",
    "RAW_ASSETS_DIR",
    "RAW_IMAGES_DIR",
    "MANIFEST_REL_PATH",
    "INDEX_REL_PATH",
    "LOG_REL_PATH",
    "PAGE_TYPES",
    "TYPE_TO_DIR",
    "DIR_TO_TYPE",
    "PAGE_STATUSES",
    "MANIFEST_STATUSES",
    "REQUIRED_FM_FIELDS",
    "INDEX_SECTIONS",
    "TYPE_TO_INDEX_SECTION",
    "INDEX_SECTION_TO_TYPE",
    "SKIP_WIKI_FILES",
    "SKIP_VAULT_DIRS",
    "RAW_ALLOWED_EXTENSIONS",
    "CONTRADICTION_TAG",
    "REQUIRED_DIRS",
    "REQUIRED_FILES",
    "ISO_DATE_RE",
    "SHA256_RE",
    "RAW_YEAR_RE",
    "RAW_MONTH_RE",
    "LOG_HEADING_RE",
    "LOG_ANY_DATED_HEADING_RE",
    "LOG_NO_MATERIAL_RE",
    "LOG_RAW_LINE_RE",
    "INDEX_H2_RE",
    "INDEX_ENTRY_RE",
    "CALLOUT_OPEN_RE",
    "CONTRADICTION_CALLOUT_RE",
    "TRANSLATION_CALLOUT_RE",
    "WIKILINK_OR_EMBED_RE",
    "WIKILINK_FULL_RE",
    "INLINE_CODE_RE",
    "FENCE_OPEN_RE",
    "FENCE_CLOSE_RE",
    "find_repo_root",
    "configure_stdio",
    "python_cmd",
    "is_ignored_vault_path",
    "is_valid_raw_source_path",
    "has_raw_symlink_component",
    "is_valid_iso_date",
    "sha256_file",
    "iter_wiki_content_pages",
    "iter_raw_files",
    "load_manifest",
    "fence_opener",
    "is_fence_closer",
    "strip_fences",
    "strip_inline_code",
    "strip_translation_blocks",
    "split_frontmatter",
    "parse_yaml_frontmatter",
]

# ---------------------------------------------------------------------------
# Schema constants & enums (SSOT for LLM Wiki)
# ---------------------------------------------------------------------------

INBOX_DIR = "00-inbox"
RAW_DIR = "01-raw"
WIKI_DIR = "02-wiki"
OUTPUTS_DIR = "03-outputs"

RAW_PREFIX = f"{RAW_DIR}/"
WIKI_PREFIX = f"{WIKI_DIR}/"
RAW_ASSETS_DIR = f"{RAW_DIR}/assets"
RAW_IMAGES_DIR = f"{RAW_DIR}/assets/images"
MANIFEST_REL_PATH = f"{RAW_DIR}/.manifest.json"
INDEX_REL_PATH = f"{WIKI_DIR}/index.md"
LOG_REL_PATH = f"{WIKI_DIR}/log.md"

PAGE_TYPES: tuple[str, ...] = ("overview", "concept", "entity", "comparison", "source")
TYPE_TO_DIR: dict[str, str] = {
    "overview": "01-overview",
    "concept": "02-concepts",
    "entity": "03-entities",
    "comparison": "04-comparisons",
    "source": "05-sources",
}
DIR_TO_TYPE: dict[str, str] = {v: k for k, v in TYPE_TO_DIR.items()}

PAGE_STATUSES: tuple[str, ...] = ("stub", "draft", "stable", "archived", "superseded")
MANIFEST_STATUSES: tuple[str, ...] = ("deferred", "ingested", "no_material")
REQUIRED_FM_FIELDS: tuple[str, ...] = (
    "title",
    "type",
    "summary",
    "tags",
    "aliases",
    "status",
    "reviewed",
    "sources",
    "created",
    "updated",
)

INDEX_SECTIONS: tuple[str, ...] = ("综述", "概念", "实体", "比较", "来源")
TYPE_TO_INDEX_SECTION: dict[str, str] = {
    "overview": "综述",
    "concept": "概念",
    "entity": "实体",
    "comparison": "比较",
    "source": "来源",
}
INDEX_SECTION_TO_TYPE: dict[str, str] = {v: k for k, v in TYPE_TO_INDEX_SECTION.items()}

SKIP_WIKI_FILES: frozenset[str] = frozenset({"index.md", "log.md"})
# All dot-prefixed directories and files are skipped uniformly alongside SKIP_VAULT_DIRS.
SKIP_VAULT_DIRS: frozenset[str] = frozenset({"references", "__pycache__"})
RAW_ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".md", ".pdf"})
CONTRADICTION_TAG = "矛盾"

REQUIRED_DIRS: tuple[str, ...] = (
    INBOX_DIR,
    RAW_DIR,
    RAW_ASSETS_DIR,
    RAW_IMAGES_DIR,
    WIKI_DIR,
    *(f"{WIKI_DIR}/{subdir}" for subdir in TYPE_TO_DIR.values()),
    OUTPUTS_DIR,
)

REQUIRED_FILES: tuple[str, ...] = (
    INDEX_REL_PATH,
    LOG_REL_PATH,
    MANIFEST_REL_PATH,
    "AGENTS.md",
    ".agents/workflows/ingest.md",
    ".agents/workflows/query.md",
    ".agents/workflows/lint.md",
    ".agents/workflows/migrate.md",
    ".agents/workflows/outputs.md",
    ".agents/templates.md",
    ".agents/style.md",
)

# ---------------------------------------------------------------------------
# Shared regular expressions
# ---------------------------------------------------------------------------

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
RAW_YEAR_RE = re.compile(r"[0-9]{4}")
RAW_MONTH_RE = re.compile(r"(?:0[1-9]|1[0-2])")

LOG_HEADING_RE = re.compile(
    r"^## \[(\d{4}-\d{2}-\d{2})\]\s+(ingest|query|lint|migrate|output)\s*\|\s*(.+)$"
)
LOG_ANY_DATED_HEADING_RE = re.compile(r"^## \[(\d{4}-\d{2}-\d{2})\]\s*(.*)$")
LOG_NO_MATERIAL_RE = re.compile(
    r"^## \[\d{4}-\d{2}-\d{2}\]\s+ingest\s*\|\s*no material:\s*(\S+)", re.IGNORECASE
)
LOG_RAW_LINE_RE = re.compile(r"^-\s*Raw:\s*(.+)$")

INDEX_H2_RE = re.compile(r"^##\s+(.+?)\s*$")
INDEX_ENTRY_RE = re.compile(r"^-\s*\[\[([^\]|#]+)(?:\|[^\]]*)?\]\](?:\s*[—–-]\s*(.*))?$")

CALLOUT_OPEN_RE = re.compile(r"^>\s*\[!([A-Za-z0-9_-]+)\][+-]?(?:\s|$)")
CONTRADICTION_CALLOUT_RE = re.compile(r"^>\s*\[!contradiction\][+-]?(?:\s|$)", re.IGNORECASE)
TRANSLATION_CALLOUT_RE = re.compile(r"^>\s*\[!translation\][+-]?(?:\s|$)", re.IGNORECASE)

WIKILINK_OR_EMBED_RE = re.compile(r"(!?)\[\[([^\[\]\n]+)\]\]")
WIKILINK_FULL_RE = re.compile(r"^\[\[[^\[\]\n]+\]\]$")
INLINE_CODE_RE = re.compile(r"(`+)([^`\n]*?)\1")

FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
FENCE_CLOSE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[ \t]*$")


# ---------------------------------------------------------------------------
# Path, date, hash & manifest helpers
# ---------------------------------------------------------------------------


def find_repo_root(start: Path | None = None) -> Path:
    """Return the repository root (parent of scripts/ by default)."""
    return start.resolve() if start is not None else Path(__file__).resolve().parent.parent


def configure_stdio() -> None:
    """Ensure stdout/stderr emit UTF-8 without crashing on legacy Windows code pages."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def python_cmd(platform: str | None = None) -> str:
    """Return the preferred Python 3 command name for user-facing CLI hints."""
    plat = sys.platform if platform is None else platform
    return "python" if plat == "win32" else "python3"


def is_ignored_vault_path(rel: Path) -> bool:
    """Return True if any path segment is hidden (starts with '.') or in SKIP_VAULT_DIRS."""
    return any(part.startswith(".") or part in SKIP_VAULT_DIRS for part in rel.parts)


def is_valid_iso_date(value: Any) -> bool:
    """Return True iff value is a valid YYYY-MM-DD calendar date string."""
    if not isinstance(value, str) or not ISO_DATE_RE.match(value):
        return False
    try:
        dt.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def sha256_file(path: Path) -> str:
    """Compute lowercase SHA256 hex digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iter_wiki_content_pages(root: Path) -> list[Path]:
    """Return sorted visible 02-wiki/**/*.md paths excluding top-level index.md and log.md."""
    wiki_dir = root / WIKI_DIR
    if not wiki_dir.is_dir():
        return []
    pages: list[Path] = []
    for path in sorted(wiki_dir.rglob("*.md")):
        rel = path.relative_to(wiki_dir)
        if is_ignored_vault_path(rel) or rel.as_posix() in SKIP_WIKI_FILES:
            continue
        pages.append(path)
    return pages


def is_valid_raw_source_path(src: str) -> bool:
    """Validate strict POSIX 01-raw/ source path: flat, YYYY/, or YYYY/MM/ (.md/.pdf)."""
    if not isinstance(src, str) or not src.startswith(RAW_PREFIX):
        return False
    if "\\" in src or "\x00" in src:
        return False
    parts = src.split("/")
    if any(not part or part in (".", "..") or part.startswith(".") for part in parts):
        return False
    if len(parts) == 2:
        pass
    elif len(parts) == 3:
        if RAW_YEAR_RE.fullmatch(parts[1]) is None:
            return False
    elif len(parts) == 4:
        if RAW_YEAR_RE.fullmatch(parts[1]) is None or RAW_MONTH_RE.fullmatch(parts[2]) is None:
            return False
    else:
        return False
    filename = parts[-1]
    dot_idx = filename.rfind(".")
    return dot_idx > 0 and filename[dot_idx:].lower() in RAW_ALLOWED_EXTENSIONS


def has_raw_symlink_component(root: Path, src: str) -> bool:
    """Return True if 01-raw/ or any path segment along src is a symlink."""
    raw_dir = root / RAW_DIR
    if raw_dir.is_symlink():
        return True
    if not isinstance(src, str) or not src.startswith(RAW_PREFIX):
        return False
    cur = raw_dir
    for part in src[len(RAW_PREFIX) :].split("/"):
        if not part:
            break
        cur = cur / part
        if cur.is_symlink():
            return True
    return False


def iter_raw_files(
    root: Path, *, errors: list[str] | None = None
) -> tuple[list[Path], list[Path]]:
    """Recursively scan 01-raw/ for .md/.pdf files, skipping dot-entries and 01-raw/assets/.

    Returns (valid_files, invalid_files), both sorted. Symlinked directories/files under
    01-raw/ (and a symlinked 01-raw/ root) are reported in invalid_files without following.
    Walk OSErrors are appended to errors when provided. Does not call is_ignored_vault_path
    so disallowed topic directories such as 01-raw/references/ are still surfaced as invalid.
    """
    raw_dir = root / RAW_DIR
    if raw_dir.is_symlink():
        return [], [raw_dir]
    if not raw_dir.is_dir():
        return [], []
    valid_files: list[Path] = []
    invalid_files: list[Path] = []

    def _on_error(exc: OSError) -> None:
        if errors is not None:
            target = exc.filename or str(raw_dir)
            errors.append(f"failed to scan {target}: {exc.strerror or exc}")

    for dirpath, dirnames, filenames in os.walk(
        raw_dir, followlinks=False, onerror=_on_error
    ):
        cur = Path(dirpath)
        is_raw_root = cur == raw_dir
        kept_dirs: list[str] = []
        for d in sorted(dirnames):
            if d.startswith(".") or (is_raw_root and d == "assets"):
                continue
            sub = cur / d
            if sub.is_symlink():
                invalid_files.append(sub)
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs
        for name in sorted(filenames):
            if name.startswith("."):
                continue
            path = cur / name
            if path.is_symlink():
                invalid_files.append(path)
                continue
            if not path.is_file() or path.suffix.lower() not in RAW_ALLOWED_EXTENSIONS:
                continue
            rel_posix = path.relative_to(root).as_posix()
            if is_valid_raw_source_path(rel_posix):
                valid_files.append(path)
            else:
                invalid_files.append(path)
    return sorted(valid_files), sorted(invalid_files)


def load_manifest(root: Path) -> tuple[list[Any] | None, str | None]:
    """Load 01-raw/.manifest.json, returning (entries, error_message)."""
    manifest_path = root / MANIFEST_REL_PATH
    if not manifest_path.is_file():
        return None, f"{MANIFEST_REL_PATH} not found"
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"invalid JSON in {MANIFEST_REL_PATH}: {exc}"
    if not isinstance(data, list):
        return None, f"{MANIFEST_REL_PATH} must be a JSON array (got {type(data).__name__})"
    return data, None


# ---------------------------------------------------------------------------
# Markdown code-fence & callout stripping helpers
# ---------------------------------------------------------------------------


def fence_opener(line: str) -> tuple[str, int] | None:
    """Return (fence_char, fence_len) if line opens a fenced code block."""
    match = FENCE_OPEN_RE.match(line)
    if not match:
        return None
    marker, info = match.groups()
    if marker[0] == "`" and "`" in info:
        return None
    return marker[0], len(marker)


def is_fence_closer(line: str, char: str, length: int) -> bool:
    """Return True if line closes an open fenced code block."""
    match = FENCE_CLOSE_RE.match(line)
    return bool(match and match.group(1)[0] == char and len(match.group(1)) >= length)


def strip_fences(text: str) -> str:
    """Remove standard Markdown fenced code blocks."""
    out: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in text.splitlines():
        if fence_char is not None:
            if is_fence_closer(line, fence_char, fence_len):
                fence_char = None
            continue
        opener = fence_opener(line)
        if opener is not None:
            fence_char, fence_len = opener
            continue
        out.append(line)
    return "\n".join(out)


def strip_inline_code(text: str) -> str:
    """Replace inline backtick code spans with a single space."""
    return INLINE_CODE_RE.sub(" ", text)


def strip_translation_blocks(text: str) -> str:
    """Strip > [!translation] callout blocks while preserving code fences and normal quotes."""
    out: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    in_translation = False

    for line in text.splitlines():
        if fence_char is not None:
            out.append(line)
            if is_fence_closer(line, fence_char, fence_len):
                fence_char = None
            continue
        opener = fence_opener(line)
        if opener is not None:
            in_translation = False
            fence_char, fence_len = opener
            out.append(line)
            continue

        stripped = line.strip()
        if in_translation:
            if stripped.startswith(">"):
                continue
            in_translation = False
        if TRANSLATION_CALLOUT_RE.match(stripped):
            in_translation = True
            continue
        out.append(line)

    return "\n".join(out)
