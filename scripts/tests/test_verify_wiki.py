import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
VERIFY_SCRIPT = SCRIPTS_DIR / "verify_wiki.py"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from wiki_common import (  # noqa: E402
    INBOX_DIR,
    INDEX_REL_PATH,
    LOG_REL_PATH,
    MANIFEST_REL_PATH,
    OUTPUTS_DIR,
    RAW_DIR,
    REQUIRED_DIRS,
    REQUIRED_FILES,
    WIKI_DIR,
    sha256_file,
)

EMPTY_INDEX = """# Wiki 索引

## 综述

## 概念

## 实体

## 比较

## 来源
"""

EMPTY_LOG = """# Wiki 操作日志

> 追加式记录。
"""


def build_valid_vault(root: Path) -> None:
    """Create a complete, valid minimal LLM Wiki fixture in root."""
    for d in REQUIRED_DIRS:
        (root / d).mkdir(parents=True, exist_ok=True)
    for f in REQUIRED_FILES:
        path = root / f
        path.parent.mkdir(parents=True, exist_ok=True)
        if f == INDEX_REL_PATH:
            path.write_text(EMPTY_INDEX, encoding="utf-8")
        elif f == LOG_REL_PATH:
            path.write_text(EMPTY_LOG, encoding="utf-8")
        elif f == MANIFEST_REL_PATH:
            path.write_text("[]\n", encoding="utf-8")
        else:
            path.write_text("# placeholder\n", encoding="utf-8")
    (root / INBOX_DIR / ".gitkeep").write_text("", encoding="utf-8")


def write_page(
    root: Path,
    subdir: str,
    stem: str,
    *,
    title: str | None = None,
    page_type: str = "concept",
    summary: str = "核心摘要",
    tags: str = '["测试"]',
    aliases: str = "[]",
    status: str = "draft",
    reviewed: str = "false",
    sources: str = '["01-raw/2026-12-23-src.md"]',
    extra_fm: str = "",
    body: str = "正文内容。\n",
) -> Path:
    t = stem if title is None else title
    fm_lines = [
        "---",
        f'title: "{t}"',
        f"type: {page_type}",
        f'summary: "{summary}"',
        f"tags: {tags}",
        f"aliases: {aliases}",
        f"status: {status}",
        f"reviewed: {reviewed}",
        f"sources: {sources}",
    ]
    if extra_fm:
        fm_lines.append(extra_fm.rstrip("\n"))
    fm_lines.extend(["created: 2026-12-23", "updated: 2026-12-23", "---", "", body])
    path = root / WIKI_DIR / subdir / f"{stem}.md"
    path.write_text("\n".join(fm_lines), encoding="utf-8")
    return path


def add_raw_and_manifest(
    root: Path,
    filename: str,
    content: bytes | str,
    status: str = "ingested",
) -> str:
    raw_path = root / RAW_DIR / filename
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        raw_path.write_bytes(content)
    else:
        raw_path.write_text(content, encoding="utf-8")
    digest = sha256_file(raw_path)
    manifest_path = root / RAW_DIR / ".manifest.json"
    entries = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries.append({"source_path": f"{RAW_DIR}/{filename}", "hash": digest, "status": status})
    manifest_path.write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return f"{RAW_DIR}/{filename}"


def run_verify(root: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(VERIFY_SCRIPT), "--root", str(root), *extra],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class VerifyWikiTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        build_valid_vault(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty_valid_vault_passes(self):
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertRegex(res.stdout.splitlines()[-1], r"^SUMMARY pass=\d+ warn=0 fail=0$")

    def test_missing_skeleton_file_fails(self):
        (self.root / "AGENTS.md").unlink()
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("missing file: AGENTS.md", res.stdout)

    def test_outputs_directory_is_not_validated(self):
        (self.root / OUTPUTS_DIR / "2026-12-23-slides.md").write_text(
            "---\nmarp: true\n---\n\n# Deck\n", encoding="utf-8"
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 0, res.stdout)

    def test_full_populated_vault_passes_including_embeds_and_overview_empty_sources(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw content\n", status="ingested")
        add_raw_and_manifest(self.root, "2026-12-23-paper.pdf", b"%PDF-1.4\n", status="deferred")
        (self.root / RAW_DIR / "assets" / "images" / "fig.png").write_bytes(b"\x89PNG\r\n")

        write_page(
            self.root,
            "05-sources",
            "来源_测试",
            page_type="source",
            extra_fm='source_url: "https://example.com"\nrelated: ["[[概念_测试]]"]',
            body="引用 [[概念_测试|概念]] 与 ![[fig.png|300]] 和 ![[2026-12-23-paper.pdf#page=2]]。\n",
        )
        write_page(
            self.root,
            "02-concepts",
            "概念_测试",
            page_type="concept",
            aliases="",  # Obsidian empty key
            body="回链 [[05-sources/来源_测试#要点]] 与 [[总览_MOC]]。\n",
        )
        write_page(
            self.root,
            "01-overview",
            "总览_MOC",
            page_type="overview",
            sources="[]",
            body="汇总 [[来源_测试]] 和 [[概念_测试]]。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n- [[总览_MOC]] — 核心摘要\n\n## 概念\n"
            "- [[概念_测试]] — 核心摘要\n\n## 实体\n\n## 比较\n\n## 来源\n- [[来源_测试]] — 核心摘要\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | 测试\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertRegex(res.stdout.splitlines()[-1], r"warn=0 fail=0$")

    def test_frontmatter_validation_errors_and_title_mismatch_warn(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        write_page(
            self.root,
            "02-concepts",
            "概念_标题不同",
            title="另一个标题",
            page_type="concept",
            body="说明。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n- [[概念_标题不同]] — 核心摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("[WARN] title-match", res.stdout)

        # Now break reviewed (string instead of bool), type/subdir mismatch, and source_url on concept
        write_page(
            self.root,
            "02-concepts",
            "概念_标题不同",
            page_type="entity",
            reviewed='"false"',
            extra_fm='source_url: "https://bad.example.com"',
        )
        res2 = run_verify(self.root)
        self.assertEqual(res2.returncode, 1)
        self.assertIn("mismatches subdir", res2.stdout)
        self.assertIn("reviewed must be bool", res2.stdout)
        self.assertIn("source_url is only allowed", res2.stdout)

    def test_bare_alias_wikilink_and_dead_embed_fail_while_code_links_ignored(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        write_page(
            self.root,
            "02-concepts",
            "概念_目标",
            aliases='["目标别名"]',
            body="代码块忽略：\n```\n[[不存在的页]]\n```\n行内忽略：`[[也不存在]]`\n",
        )
        write_page(
            self.root,
            "02-concepts",
            "概念_引用方",
            body="错误裸别名 [[目标别名]] 与死嵌入 ![[missing.png|200]]。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n"
            "- [[概念_目标]] — 摘要\n- [[概念_引用方]] — 摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("dead link [[目标别名]]", res.stdout)
        self.assertIn("dead embed ![[missing.png|200]]", res.stdout)
        self.assertNotIn("不存在的页", res.stdout)
        self.assertNotIn("也不存在", res.stdout)

    def test_duplicate_stem_and_alias_collision_fail(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        write_page(self.root, "02-concepts", "同名页", page_type="concept", aliases='["共享别名"]')
        write_page(self.root, "03-entities", "同名页", page_type="entity", aliases='["共享别名"]')
        write_page(self.root, "01-overview", "综述页", page_type="overview", sources="[]", aliases='["同名页"]')
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("[FAIL] unique-names", res.stdout)
        self.assertIn("[FAIL] aliases", res.stdout)

    def test_orphan_excludes_index_and_log_and_stub_rot_warns(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        write_page(
            self.root,
            "02-concepts",
            "概念_孤立桩页",
            status="stub",
            body="自链 [[概念_孤立桩页]] 不算入链。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n- [[概念_孤立桩页]] — 摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n- 新建: [[概念_孤立桩页]]\n",
            encoding="utf-8",
        )
        res = run_verify(self.root, "--today", "2027-02-10")
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("[WARN] orphans", res.stdout)
        self.assertIn("概念_孤立桩页", res.stdout)
        self.assertIn("[WARN] stub-rot", res.stdout)

    def test_contradiction_callout_and_tag_bidirectional_check(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        write_page(
            self.root,
            "02-concepts",
            "概念_缺标签",
            tags='["测试"]',
            body="> [!contradiction] A vs B\n> 两种说法冲突。\n",
        )
        write_page(
            self.root,
            "02-concepts",
            "概念_缺框",
            tags='["矛盾"]',
            body="正文没有任何矛盾块。\n",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("missing tag '矛盾'", res.stdout)
        self.assertIn("no [!contradiction]", res.stdout)

    def test_manifest_sha256_tamper_and_log_reconcile_and_ordering(self):
        add_raw_and_manifest(self.root, "2026-12-23-a.md", "Original\n", status="ingested")
        add_raw_and_manifest(self.root, "2026-12-23-b.md", "No material\n", status="no_material")
        # Tamper with raw file after archival
        (self.root / RAW_DIR / "2026-12-23-a.md").write_text("Tampered!\n", encoding="utf-8")
        # Out-of-order log and missing b.md
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n"
            "## [2026-12-25] query | second\n\n"
            "## [2026-12-23] ingest | first\n- Raw: 01-raw/2026-12-23-a.md\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("SHA256 mismatch", res.stdout)
        self.assertIn("no_material manifest entry missing", res.stdout)
        self.assertIn("non-decreasing chronological order", res.stdout)

    def test_index_bidirectional_sync_and_inbox_pending_hint(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        write_page(self.root, "02-concepts", "概念_漏登记", page_type="concept")
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n\n## 实体\n\n## 比较\n\n## 来源\n- [[不存在的页]] — 幽灵\n",
            encoding="utf-8",
        )
        (self.root / INBOX_DIR / "clip-1.md").write_text("# clip\n", encoding="utf-8")
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn(f"missing from {INDEX_REL_PATH}", res.stdout)
        self.assertIn("nonexistent page [[不存在的页]]", res.stdout)
        self.assertIn("[WARN] inbox: 1 pending file(s)", res.stdout)

    def test_dead_link_in_related_and_unquoted_related_fail(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        write_page(
            self.root,
            "02-concepts",
            "概念_死链关联",
            extra_fm='related: ["[[不存在的关联页]]"]',
        )
        write_page(
            self.root,
            "02-concepts",
            "概念_未加引号关联",
            extra_fm="related: [[[概念_死链关联]]]",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("dead link [[不存在的关联页]]", res.stdout)
        self.assertIn('related must be a list of quoted "[[wikilink]]" strings', res.stdout)

    def test_table_escaped_pipe_links_and_embeds_and_vault_raw_links(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        add_raw_and_manifest(self.root, "2026-12-23-paper.pdf", b"%PDF-1.4\n", status="deferred")
        (self.root / RAW_DIR / "assets" / "fig.png").write_bytes(b"\x89PNG\r\n")
        write_page(
            self.root,
            "02-concepts",
            "概念_甲",
            aliases='["甲别名"]',
            body="| 项 | 链接 |\n| --- | --- |\n| 乙 | [[概念_乙\\|显示乙]] |\n| 图 | ![[fig.png\\|300]] |\n",
        )
        write_page(
            self.root,
            "02-concepts",
            "概念_乙",
            body="链向 [[概念_甲]]、原文 [[2026-12-23-src]] 与 PDF [[2026-12-23-paper.pdf]]。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n"
            "- [[概念_甲]] — 摘要\n- [[概念_乙]] — 摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertRegex(res.stdout.splitlines()[-1], r"warn=0 fail=0$")

        # Bare alias must still fail even with vault-wide filename fallback
        write_page(self.root, "02-concepts", "概念_乙", body="裸别名 [[甲别名\\|显示]]。\n")
        res2 = run_verify(self.root)
        self.assertEqual(res2.returncode, 1)
        self.assertIn("dead link [[甲别名\\|显示]]", res2.stdout)
        self.assertIn("alias of [[概念_甲]]", res2.stdout)

    def test_non_scalar_type_reports_frontmatter_fail_without_traceback(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        write_page(self.root, "02-concepts", "概念_坏类型", page_type="[concept]")
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n- [[概念_坏类型]] — 摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertNotIn("Traceback", res.stderr)
        self.assertIn("[FAIL] frontmatter", res.stdout)
        self.assertRegex(res.stdout.splitlines()[-1], r"^SUMMARY pass=\d+ warn=\d+ fail=\d+$")

    def test_skip_vault_dirs_prunes_qmd_and_existing_ignored_dirs(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        # Create decoy README.md inside .qmd/node_modules and all existing skipped dirs
        for ignored in (
            ".qmd/node_modules/pkg/README.md",
            ".git/README.md",
            ".obsidian/README.md",
            "references/README.md",
            "__pycache__/README.md",
        ):
            p = self.root / ignored
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# decoy\n", encoding="utf-8")

        # Valid vault with .qmd/node_modules present must pass cleanly
        write_page(self.root, "02-concepts", "概念_正常", body="引用 [[概念_正常]]。\n")
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n- [[概念_正常]] — 摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res_ok = run_verify(self.root)
        self.assertEqual(res_ok.returncode, 0, res_ok.stdout)

        # Dead link [[README]] must NOT falsely resolve to any skipped dir's README.md
        write_page(self.root, "02-concepts", "概念_正常", body="死链 [[README]]。\n")
        res_fail = run_verify(self.root)
        self.assertEqual(res_fail.returncode, 1, res_fail.stdout)
        self.assertIn("dead link [[README]]", res_fail.stdout)

    def test_hidden_dirs_and_files_are_excluded_from_vault_index(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        (self.root / "README.md").write_text("# Vault README\n", encoding="utf-8")
        (self.root / RAW_DIR / "assets" / "fig.png").write_bytes(b"\x89PNG\r\n")
        # Create hidden/ignored files (outside and inside 02-wiki/) self-contained in temp vault
        for hidden_rel, content in (
            (".agents/workflows/ingest.md", "# ingest\n"),
            (".agents/templates.md", "# templates\n"),
            (".github/assets/hero.svg", "<svg/>\n"),
            (".hidden.md", "# hidden\n"),
            ("01-raw/assets/.secret.md", "# secret\n"),
            ("02-wiki/02-concepts/.cache/Ghost.md", "# ghost\n"),
            ("02-wiki/02-concepts/.private.md", "# private\n"),
            ("02-wiki/02-concepts/.draft.md", "# rough draft without frontmatter\n"),
            ("02-wiki/02-concepts/references/Topic.md", "# ignored references topic\n"),
        ):
            p = self.root / hidden_rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")

        # Unreferenced hidden/ignored files inside 02-wiki/ must not trigger frontmatter/index FAIL,
        # while visible paths with ./ prefix or different case must resolve cleanly.
        write_page(
            self.root,
            "02-concepts",
            "概念_隐藏测试",
            body=(
                "可见路径：[[./readme]]、[[01-raw/2026-12-23-SRC]]、[[./01-raw/2026-12-23-src]]、"
                "[[02-wiki/INDEX]]、![[./01-raw/assets/FIG.PNG]]。\n"
            ),
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n- [[概念_隐藏测试]] — 摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res_ok = run_verify(self.root)
        self.assertEqual(res_ok.returncode, 0, res_ok.stdout)
        self.assertIn("[PASS] frontmatter", res_ok.stdout)
        self.assertIn("[PASS] index", res_ok.stdout)
        self.assertIn("[PASS] links", res_ok.stdout)

        # Links and embeds pointing to hidden/ignored dirs or files (including inside 02-wiki/) must all fail
        write_page(
            self.root,
            "02-concepts",
            "概念_隐藏测试",
            body=(
                "隐藏目标：[[ingest]]、[[templates]]、[[.agents/templates]]、[[./.agents/TEMPLATES]]、"
                "![[hero.svg]]、![[./.github/assets/HERO.SVG]]、[[.hidden]]、![[.hidden.md]]、[[.secret]]、"
                "[[Ghost]]、[[.private]]、[[02-wiki/02-concepts/.cache/Ghost]]、[[02-concepts/.private]]、"
                "![[Ghost]]、![[.private]]、[[Topic]]。\n"
            ),
        )
        res_fail = run_verify(self.root)
        self.assertEqual(res_fail.returncode, 1, res_fail.stdout)
        self.assertIn("[PASS] frontmatter", res_fail.stdout)
        self.assertIn("[PASS] index", res_fail.stdout)
        for expected in (
            "dead link [[ingest]]",
            "dead link [[templates]]",
            "dead link [[.agents/templates]]",
            "dead link [[./.agents/TEMPLATES]]",
            "dead embed ![[hero.svg]]",
            "dead embed ![[./.github/assets/HERO.SVG]]",
            "dead link [[.hidden]]",
            "dead embed ![[.hidden.md]]",
            "dead link [[.secret]]",
            "dead link [[Ghost]]",
            "dead link [[.private]]",
            "dead link [[02-wiki/02-concepts/.cache/Ghost]]",
            "dead link [[02-concepts/.private]]",
            "dead embed ![[Ghost]]",
            "dead embed ![[.private]]",
            "dead link [[Topic]]",
        ):
            self.assertIn(expected, res_fail.stdout)

    def test_case_insensitive_and_dot_slash_links_restore_inbound_orphans(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        (self.root / "README.md").write_text("# Vault README\n", encoding="utf-8")
        write_page(
            self.root,
            "02-concepts",
            "概念_CaseA",
            body="嵌入 ![[./02-wiki/02-concepts/概念_caseb]] 并引用 [[./readme]]。\n",
        )
        write_page(
            self.root,
            "02-concepts",
            "概念_CaseB",
            body="互链 [[02-concepts/概念_casea]]。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n"
            "- [[概念_CaseA]] — 摘要\n- [[概念_CaseB]] — 摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("[PASS] links", res.stdout)
        self.assertIn("[PASS] orphans", res.stdout)
        self.assertRegex(res.stdout.splitlines()[-1], r"warn=0 fail=0$")

    def test_non_wiki_same_stem_link_does_not_satisfy_wiki_page_inbound(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        report_path = self.root / OUTPUTS_DIR / "reports" / "Topic.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text("# Report\n", encoding="utf-8")

        write_page(self.root, "02-concepts", "Topic", body="回链 [[概念_引用方]]。\n")
        write_page(self.root, "02-concepts", "概念_引用方", body="仅引用报告 [[reports/Topic]]。\n")
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n"
            "- [[Topic]] — 摘要\n- [[概念_引用方]] — 摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("[PASS] links", res.stdout)
        self.assertIn("[WARN] orphans", res.stdout)
        self.assertIn("  - Topic", res.stdout)
        self.assertNotIn("  - 概念_引用方", res.stdout)

    def test_exact_case_match_wins_over_case_insensitive_collision(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        write_page(self.root, "02-concepts", "Topic", page_type="concept", body="回链 [[总览_入口]]。\n")
        write_page(self.root, "03-entities", "topic", page_type="entity", body="回链 [[总览_入口]]。\n")
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n- [[总览_入口]] — 摘要\n\n## 概念\n- [[Topic]] — 摘要\n\n"
            "## 实体\n- [[topic]] — 摘要\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )

        # Exact wikilink [[Topic]] must credit 02-wiki/02-concepts/Topic.md only (leaving topic orphan)
        write_page(
            self.root,
            "01-overview",
            "总览_入口",
            page_type="overview",
            sources="[]",
            body="仅精确链接 [[Topic]]。\n",
        )
        res_link = run_verify(self.root)
        self.assertEqual(res_link.returncode, 0, res_link.stdout)
        self.assertIn("[PASS] links", res_link.stdout)
        self.assertIn("[WARN] orphans: 1 orphan page(s)", res_link.stdout)
        self.assertIn("  - topic", res_link.stdout)
        self.assertNotIn("  - Topic", res_link.stdout)

        # Exact embed ![[topic]] must credit 02-wiki/03-entities/topic.md only (leaving Topic orphan)
        write_page(
            self.root,
            "01-overview",
            "总览_入口",
            page_type="overview",
            sources="[]",
            body="仅精确嵌入 ![[topic]]。\n",
        )
        res_embed = run_verify(self.root)
        self.assertEqual(res_embed.returncode, 0, res_embed.stdout)
        self.assertIn("[PASS] links", res_embed.stdout)
        self.assertIn("[WARN] orphans: 1 orphan page(s)", res_embed.stdout)
        self.assertIn("  - Topic", res_embed.stdout)
        self.assertNotIn("  - topic", res_embed.stdout)

    def test_exact_non_wiki_match_beats_wiki_lower_fallback_and_ambiguous_suffix_returns_none(self):
        from verify_reconcile import _VaultIndex, _record_unique, _resolve_embed

        # Case 1 (R4-S1): 02-wiki/02-concepts/Topic.md + 03-outputs/reports/topic.md coexist;
        # [[topic]] and ![[topic]] must resolve to 03-outputs/reports/topic.md, leaving Topic orphan.
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        report_path = self.root / OUTPUTS_DIR / "reports" / "topic.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text("# Lowercase report\n", encoding="utf-8")

        write_page(self.root, "02-concepts", "Topic", body="回链 [[概念_引用方]]。\n")
        write_page(
            self.root,
            "02-concepts",
            "概念_引用方",
            body="精确小写链接 [[topic]] 与嵌入 ![[topic]]。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n"
            "- [[Topic]] — 摘要\n- [[概念_引用方]] — 摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("[PASS] links", res.stdout)
        self.assertIn("[WARN] orphans: 1 orphan page(s)", res.stdout)
        self.assertIn("  - Topic", res.stdout)
        self.assertNotIn("  - 概念_引用方", res.stdout)

        # Case 2 (R4-S2 & R5-S1): colliding full/suffix case-variant paths must remain ambiguous
        paths = (
            "01-raw/media/fig.png",
            "01-raw/media/Fig.png",
            "03-outputs/media/fig.png",
            "03-outputs/01-raw/media/fig.png",
        )
        rel_paths_lower: dict[str, str | None] = {}
        basenames_exact: dict[str, str] = {}
        basenames_lower: dict[str, str | None] = {}
        for p in paths:
            _record_unique(rel_paths_lower, p.lower(), p)
            name = Path(p).name
            basenames_exact.setdefault(name, p)
            _record_unique(basenames_lower, name.lower(), p)
        vault = _VaultIndex(
            rel_paths=set(paths),
            rel_paths_lower=rel_paths_lower,
            basenames_exact=basenames_exact,
            basenames_lower=basenames_lower,
            md_stems_exact={},
            md_stems_lower={},
        )
        self.assertIsNone(_resolve_embed("media/FIG.PNG", vault))
        self.assertIsNone(_resolve_embed("01-raw/media/FIG.PNG", vault))

    def test_duplicate_wiki_prefix_link_and_image_source_both_fail(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        (self.root / RAW_DIR / "assets" / "images" / "pic.jpg").write_bytes(b"\xff\xd8\xff\xe0")
        write_page(
            self.root,
            "02-concepts",
            "概念_目标",
            body="正常内容。\n",
        )
        write_page(
            self.root,
            "02-concepts",
            "概念_异常",
            sources='["01-raw/assets/images/pic.jpg"]',
            body="重复前缀 [[02-wiki/02-wiki/02-concepts/概念_目标]]。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n"
            "- [[概念_目标]] — 摘要\n- [[概念_异常]] — 摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | x\n- Raw: 01-raw/2026-12-23-src.md\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("source must be 01-raw/<file>, 01-raw/YYYY/<file>, or 01-raw/YYYY/MM/<file> (.md/.pdf)", res.stdout)
        self.assertIn("dead link [[02-wiki/02-wiki/02-concepts/概念_目标]]", res.stdout)

    def test_init_creates_missing_ledgers_and_is_idempotent(self):
        for rel in ("01-raw/.manifest.json", "02-wiki/index.md", "02-wiki/log.md"):
            (self.root / rel).unlink()
        res_missing = run_verify(self.root)
        self.assertEqual(res_missing.returncode, 1)
        self.assertIn("verify_wiki.py --init", res_missing.stderr)

        res_init = run_verify(self.root, "--init")
        self.assertEqual(res_init.returncode, 0, res_init.stdout + res_init.stderr)
        self.assertIn("[INIT] created 01-raw/.manifest.json", res_init.stdout)
        self.assertIn("[INIT] created 02-wiki/index.md", res_init.stdout)
        self.assertIn("[INIT] created 02-wiki/log.md", res_init.stdout)
        self.assertRegex(res_init.stdout.splitlines()[-1], r"warn=0 fail=0$")

        # Verify --init never overwrites existing user ledger content
        custom_log = (self.root / "02-wiki/log.md").read_text(encoding="utf-8") + "\n## [2026-12-26] query | test\n"
        (self.root / "02-wiki/log.md").write_text(custom_log, encoding="utf-8")
        res_again = run_verify(self.root, "--init")
        self.assertEqual(res_again.returncode, 0, res_again.stdout)
        self.assertNotIn("[INIT] created", res_again.stdout)
        self.assertEqual((self.root / "02-wiki/log.md").read_text(encoding="utf-8"), custom_log)

    def test_missing_manifest_with_archived_raw_hints_restore_not_init(self):
        (self.root / RAW_DIR / "2026-12-23-archived.md").write_text("Archived.\n", encoding="utf-8")
        (self.root / MANIFEST_REL_PATH).unlink()
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("Restore the original manifest", res.stderr)
        self.assertNotIn("verify_wiki.py --init", res.stderr)

    def test_superseded_page_keeping_contradiction_tag_still_fails(self):
        add_raw_and_manifest(self.root, "2026-12-23-src.md", "Raw\n", status="ingested")
        write_page(
            self.root,
            "02-concepts",
            "概念_旧页已合并",
            status="superseded",
            tags='["矛盾"]',
            body="本页内容已并入他页，正文已无矛盾块。\n",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("no [!contradiction]", res.stdout)

    def test_time_buckets_and_flat_coexist_pass(self):
        top = add_raw_and_manifest(self.root, "2026-12-23-top.md", "Top\n", status="ingested")
        yr = add_raw_and_manifest(self.root, "2026/2026-year.md", "Year\n", status="ingested")
        ym = add_raw_and_manifest(self.root, "2026/12/2026-12-month.pdf", b"%PDF-1.4\n", status="ingested")
        write_page(
            self.root,
            "01-overview",
            "总览_分桶",
            page_type="overview",
            sources=json.dumps([top, yr, ym]),
            body="覆盖顶层与分桶原文，参见 [[来源_分桶]]。\n",
        )
        write_page(
            self.root,
            "05-sources",
            "来源_分桶",
            page_type="source",
            sources=json.dumps([yr]),
            body="归档于 [[总览_分桶]]。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n- [[总览_分桶]] — 核心摘要\n\n## 概念\n\n## 实体\n\n## 比较\n\n## 来源\n- [[来源_分桶]] — 核心摘要\n",
            encoding="utf-8",
        )
        (self.root / WIKI_DIR / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | buckets\n"
            f"- Raw: {top}\n- Raw: {yr}\n- Raw: {ym}\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertRegex(res.stdout.splitlines()[-1], r"warn=0 fail=0$")

    def test_cross_bucket_duplicate_basename_case_insensitive_fails(self):
        p1 = add_raw_and_manifest(self.root, "2026/Report.md", "First\n", status="ingested")
        p2 = add_raw_and_manifest(self.root, "2026/01/report.md", "Second\n", status="ingested")
        (self.root / WIKI_DIR / "log.md").write_text(
            f"# Wiki 操作日志\n\n## [2026-12-23] ingest | dup\n- Raw: {p1}\n- Raw: {p2}\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("duplicate raw basename (case-insensitive) 'report.md'", res.stdout)
        self.assertIn(p1, res.stdout)
        self.assertIn(p2, res.stdout)

    def test_invalid_topic_dir_including_references_fails(self):
        for rel in ("01-raw/ai/topic.md", "01-raw/references/ref.md"):
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("Disallowed\n", encoding="utf-8")
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("invalid raw file path 01-raw/ai/topic.md", res.stdout)
        self.assertIn("invalid raw file path 01-raw/references/ref.md", res.stdout)
        self.assertNotIn("file not registered in manifest: 01-raw/ai/topic.md", res.stdout)
        self.assertNotIn("file not registered in manifest: 01-raw/references/ref.md", res.stdout)

    def test_invalid_month_and_deep_nesting_fail(self):
        for rel in (
            "01-raw/2026/00/m00.md",
            "01-raw/2026/13/m13.md",
            "01-raw/2026/01/extra/deep.md",
        ):
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("Bad bucket\n", encoding="utf-8")
        manifest_path = self.root / RAW_DIR / ".manifest.json"
        manifest_path.write_text(
            json.dumps(
                [
                    {
                        "source_path": "01-raw/2026/13/m13.md",
                        "hash": "0" * 64,
                        "status": "deferred",
                    }
                ]
            ),
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("invalid raw file path 01-raw/2026/00/m00.md", res.stdout)
        self.assertIn("invalid raw file path 01-raw/2026/13/m13.md", res.stdout)
        self.assertIn("invalid raw file path 01-raw/2026/01/extra/deep.md", res.stdout)
        self.assertIn("01-raw/2026/13/m13.md: manifest only tracks", res.stdout)

    def test_hidden_raw_file_and_trash_dir_ignored(self):
        (self.root / RAW_DIR / ".hidden.md").write_text("Hidden\n", encoding="utf-8")
        trash_file = self.root / RAW_DIR / ".trash" / "old.md"
        trash_file.parent.mkdir(parents=True, exist_ok=True)
        trash_file.write_text("Trashed\n", encoding="utf-8")
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertRegex(res.stdout.splitlines()[-1], r"warn=0 fail=0$")

    def test_missing_manifest_with_bucketed_raw_hints_restore_not_init(self):
        bucketed = self.root / RAW_DIR / "2026" / "2026-archived.md"
        bucketed.parent.mkdir(parents=True, exist_ok=True)
        bucketed.write_text("Archived.\n", encoding="utf-8")
        (self.root / MANIFEST_REL_PATH).unlink()
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("Restore the original manifest", res.stderr)
        self.assertNotIn("verify_wiki.py --init", res.stderr)

    @unittest.skipIf(sys.platform == "win32", "symlinks require elevated privileges on Windows")
    def test_raw_symlink_escape_rejected_and_forbidden_in_scan(self):
        outside = self.root / "outside.md"
        outside.write_text("Secret\n", encoding="utf-8")
        sym = self.root / RAW_DIR / "escape.md"
        sym.symlink_to(outside)
        # Unreferenced symlink must also FAIL
        res_scan = run_verify(self.root)
        self.assertEqual(res_scan.returncode, 1)
        self.assertIn("symlink is forbidden under 01-raw/: 01-raw/escape.md", res_scan.stdout)
        # Referencing symlink in sources must FAIL with symlink forbidden message
        write_page(
            self.root,
            "02-concepts",
            "概念_越界",
            sources='["01-raw/escape.md"]',
            body="内容。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n- [[概念_越界]] — 核心摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        res_esc = run_verify(self.root)
        self.assertEqual(res_esc.returncode, 1)
        self.assertIn("symlink is forbidden under 01-raw/: '01-raw/escape.md'", res_esc.stdout)

    @unittest.skipIf(sys.platform == "win32", "symlinks require elevated privileges on Windows")
    def test_raw_symlink_to_assets_even_with_matching_manifest_hash_fails(self):
        secret = self.root / RAW_DIR / "assets" / "secret.md"
        secret.write_text("Hidden asset note\n", encoding="utf-8")
        sym = self.root / RAW_DIR / "alias-secret.md"
        sym.symlink_to(secret)
        digest = sha256_file(secret)
        (self.root / RAW_DIR / ".manifest.json").write_text(
            json.dumps(
                [
                    {
                        "source_path": "01-raw/alias-secret.md",
                        "hash": digest,
                        "status": "deferred",
                    }
                ]
            ),
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("symlink is forbidden under 01-raw/: 01-raw/alias-secret.md", res.stdout)
        self.assertIn("01-raw/alias-secret.md: symlink is forbidden under 01-raw/", res.stdout)

    @unittest.skipIf(sys.platform == "win32", "symlinks require elevated privileges on Windows")
    def test_raw_symlink_bucket_dir_to_assets_fails(self):
        assets = self.root / RAW_DIR / "assets"
        secret = assets / "secret.md"
        secret.write_text("Hidden asset note\n", encoding="utf-8")
        year_link = self.root / RAW_DIR / "2026"
        year_link.symlink_to(assets)
        write_page(
            self.root,
            "02-concepts",
            "概念_桶符号链接",
            sources='["01-raw/2026/secret.md"]',
            body="内容。\n",
        )
        (self.root / WIKI_DIR / "index.md").write_text(
            "# Wiki 索引\n\n## 综述\n\n## 概念\n- [[概念_桶符号链接]] — 核心摘要\n\n## 实体\n\n## 比较\n\n## 来源\n",
            encoding="utf-8",
        )
        res = run_verify(self.root)
        self.assertEqual(res.returncode, 1)
        self.assertIn("symlink is forbidden under 01-raw/: 01-raw/2026", res.stdout)
        self.assertIn("symlink is forbidden under 01-raw/: '01-raw/2026/secret.md'", res.stdout)

    def test_os_walk_onerror_fails_manifest_and_suppresses_init_hint(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout
        from unittest import mock

        import verify_wiki

        def failing_walk(top, topdown=True, onerror=None, followlinks=False):
            if onerror is not None:
                onerror(PermissionError(13, "Permission denied", str(top)))
            return iter(())

        # 1. With manifest present: verify_reconcile reports FAIL (no false PASS)
        with mock.patch("wiki_common.os.walk", side_effect=failing_walk):
            results = verify_wiki.run_all_checks(self.root)
        manifest_res = next(r for r in results if r.name == "manifest")
        self.assertEqual(manifest_res.status, "FAIL")
        self.assertTrue(any("Permission denied" in d for d in manifest_res.details))

        # 2. With manifest missing: stderr must NOT suggest running --init
        (self.root / MANIFEST_REL_PATH).unlink()
        out_buf, err_buf = io.StringIO(), io.StringIO()
        with (
            mock.patch("wiki_common.os.walk", side_effect=failing_walk),
            redirect_stdout(out_buf),
            redirect_stderr(err_buf),
        ):
            rc = verify_wiki.main(["--root", str(self.root)])
        self.assertEqual(rc, 1)
        err_text = err_buf.getvalue()
        self.assertIn("scan was incomplete", err_text)
        self.assertIn("Permission denied", err_text)
        self.assertNotIn("verify_wiki.py --init", err_text)


if __name__ == "__main__":
    unittest.main()
