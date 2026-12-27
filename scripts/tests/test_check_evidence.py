import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
CHECK_SCRIPT = SCRIPTS_DIR / "check_evidence.py"


def run_checker(root: Path, *args: str, cwd: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CHECK_SCRIPT), "--root", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=cwd,
    )


def make_page(
    body: str,
    *,
    sources: str = '["01-raw/2026-12-23-src.md"]',
    page_type: str = "concept",
    status: str = "draft",
    created: str = "2026-12-23",
    updated: str = "2026-12-23",
) -> str:
    return (
        "---\n"
        'title: "测试页"\n'
        f"type: {page_type}\n"
        'summary: "包含数字 99,999 与日期 2099-01-01 的摘要"\n'
        'tags: ["测试"]\n'
        "aliases: []\n"
        f"status: {status}\n"
        "reviewed: false\n"
        f"sources: {sources}\n"
        f"created: {created}\n"
        f"updated: {updated}\n"
        "---\n\n"
        f"{body}\n"
    )


class EvidenceTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "01-raw" / "assets").mkdir(parents=True)
        (self.root / "02-wiki" / "02-concepts").mkdir(parents=True)
        (self.root / "02-wiki" / "01-overview").mkdir(parents=True)
        (self.root / "02-wiki" / "05-sources").mkdir(parents=True)
        (self.root / "02-wiki" / "index.md").write_text("# Wiki 索引\n", encoding="utf-8")
        (self.root / "02-wiki" / "log.md").write_text("# Wiki 操作日志\n", encoding="utf-8")
        (self.root / "01-raw" / ".manifest.json").write_text("[]\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def write_raw(self, name: str, content: str | bytes) -> None:
        p = self.root / "01-raw" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            p.write_bytes(content)
        else:
            p.write_text(content, encoding="utf-8")

    def write_wiki(self, rel: str, content: str) -> None:
        p = self.root / "02-wiki" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


class PlanRowTransformationsTest(EvidenceTestCase):
    """Dedicated tests covering every single row (1-9) of plan §4.2."""

    # Row 1: Read YAML sources: (repo-root relative) instead of H1 > Raw:
    def test_row1_reads_yaml_sources_not_h1_raw_blockquote(self):
        self.write_raw("2026-12-23-src.md", "Ghostty reached 42K stars in April 2026.\n")
        self.write_wiki(
            "02-concepts/a.md",
            make_page("Ghostty has 42K stars.", sources='["01-raw/2026-12-23-src.md"]'),
        )
        # Page with only body > Raw: and no YAML sources: must be flagged as missing sources
        self.write_wiki(
            "02-concepts/legacy.md",
            "# Legacy\n\n> Raw: [src](../../01-raw/2026-12-23-src.md)\n\nGhostty has 42K stars.\n",
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertIn("0 fidelity suspect(s)", res.stdout)
        self.assertIn("02-wiki/02-concepts/legacy.md", res.stdout)
        self.assertIn("article has no sources field", res.stdout)

    # Row 2: Strip YAML frontmatter before extracting candidates
    def test_row2_frontmatter_dates_and_numbers_are_not_extracted(self):
        self.write_raw("2026-12-23-src.md", "Simple prose without any numbers or dates.\n")
        self.write_wiki(
            "02-concepts/a.md",
            make_page("No numeric claims in body.", created="2026-12-23", updated="2026-12-24"),
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertIn("0 fidelity suspect(s)", res.stdout)
        self.assertNotIn("2026-12-23", res.stdout)
        self.assertNotIn("99,999", res.stdout)
        self.assertNotIn("2099-01-01", res.stdout)

    # Row 3: Raw side strips ONLY YAML frontmatter and > [!translation] blocks
    def test_row3_raw_strips_yaml_and_translation_but_keeps_leading_quote(self):
        raw = """---
source: "https://example.com/post"
created: 2026-01-01
tags:
  - "ai"
---

> The terminal should feel invisible to users in daily work.

> [!translation] 中文译文
> 译文里编造的 88,888 与 2025-05-05 不应算作英文原文证据。

Actual body reached 42K stars.
"""
        self.write_raw("2026-12-23-src.md", raw)
        # Real leading quote passes; YAML date (2026-01-01) and translation number (88,888) are flagged!
        body = (
            'The author wrote "The terminal should feel invisible to users in daily work".\n'
            "Stars: 42K. Fake from translation: 88,888. Fake from raw YAML: 2026-01-01."
        )
        self.write_wiki("02-concepts/a.md", make_page(body))
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("invisible to users", res.stdout)
        self.assertNotIn("- 42K", res.stdout)
        self.assertIn("- 88,888", res.stdout)
        self.assertIn("- 2026-01-01", res.stdout)

    # Row 4: Callout blocks skipped as verbatim quote, but numbers/dates inside ARE checked
    def test_row4_callout_skips_verbatim_quote_but_checks_numbers_and_dates(self):
        self.write_raw("2026-12-23-src.md", "Revenue reached 10,000 on 2026-06-15.\n")
        body = (
            "> [!contradiction] 来源A 与 来源B 存在明显分歧需要人工核对\n"
            "> 来源A 给出 10,000（2026-06-15），而此处误写为 77,777（2026-08-08）。\n"
        )
        self.write_wiki("02-concepts/a.md", make_page(body))
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("明显分歧", res.stdout)
        self.assertNotIn("- 10,000", res.stdout)
        self.assertNotIn("- 2026-06-15", res.stdout)
        self.assertIn("- 77,777", res.stdout)
        self.assertIn("- 2026-08-08", res.stdout)

    # Row 5: strip_noise strips [[...]] wikilinks and ![[...]] embeds first
    def test_row5_wikilinks_and_embeds_stripped_before_extraction(self):
        self.write_raw("2026-12-23-src.md", "Plain text without numbers.\n")
        body = (
            "参见 [[2026-12-23-karpathy-llm-wiki]] 与 [[2025-11-11-note|说明]]。\n"
            "插图如下：![[2026-12-23-diagram.png|300]] 和 ![[paper-2024.pdf#page=12]]。\n"
        )
        self.write_wiki("02-concepts/a.md", make_page(body))
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertIn("0 fidelity suspect(s)", res.stdout)

    # Row 6: Chinese quotes 「」『』 and CJK threshold = 8 chars (non-CJK stays 15)
    def test_row6_chinese_quotes_and_cjk_vs_ascii_thresholds(self):
        self.write_raw("2026-12-23-src.md", "原文提到知识库应当持续复利增长。\n")
        body = (
            "短中文不检：「七个字不算长」与『也是七个字』。\n"
            "八字中文命中原文：「知识库应当持续复利」\n"
            "八字中文未命中：『这是编造的八字引文』\n"
            'Short ASCII (14): "fourteen chars"\n'
            'Long ASCII (15+): "fifteen chars!!"\n'
        )
        self.write_wiki("02-concepts/a.md", make_page(body))
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("七个字不算长", res.stdout)
        self.assertNotIn("也是七个字", res.stdout)
        self.assertNotIn("知识库应当持续复利", res.stdout)
        self.assertIn("- 这是编造的八字引文", res.stdout)
        self.assertNotIn("fourteen chars", res.stdout)
        self.assertIn("- fifteen chars", res.stdout)

    # Row 7: PDF handled by extension (no UnicodeDecodeError), listed in manual section & unreferenced scan
    def test_row7_pdf_manual_review_and_unreferenced_pdf_scan(self):
        # Non-UTF-8 binary PDF bytes would crash read_text("utf-8") if not branched by extension
        self.write_raw("2026-12-23-cited.pdf", b"%PDF-1.4\n\xff\xfe\x80\x81binary")
        self.write_raw("2026-12-23-orphan.pdf", b"%PDF-1.4\n\xff\xfeorphan")
        self.write_raw("assets/diagram.png", b"\x89PNG\r\n")
        self.write_wiki(
            "05-sources/paper.md",
            make_page(
                "Paper claims 99.9% accuracy.",
                page_type="source",
                sources='["01-raw/2026-12-23-cited.pdf"]',
            ),
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertIn("## 无法机械核查（需人工）", res.stdout)
        self.assertIn("- 01-raw/2026-12-23-cited.pdf", res.stdout)
        self.assertIn("0 fidelity suspect(s)", res.stdout)
        self.assertIn("0 evidence error(s)", res.stdout)
        self.assertIn("1 PDF manual review item(s)", res.stdout)
        self.assertIn("- 01-raw/2026-12-23-orphan.pdf", res.stdout)
        self.assertNotIn("diagram.png", res.stdout)

    # Row 8: status: archived or (type: overview and sources: []) exempted
    def test_row8_archived_and_overview_moc_exempted(self):
        self.write_wiki(
            "01-overview/moc.md",
            make_page("Summary mentions 42K.", page_type="overview", sources="[]"),
        )
        self.write_wiki(
            "02-concepts/old.md",
            make_page("Archived snapshot 999K.", page_type="concept", status="archived", sources="[]"),
        )
        self.write_wiki(
            "02-concepts/bad.md",
            make_page("Missing sources 123K.", page_type="concept", status="draft", sources="[]"),
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("01-overview/moc.md", res.stdout)
        self.assertNotIn("02-concepts/old.md", res.stdout)
        self.assertIn("02-wiki/02-concepts/bad.md", res.stdout)
        self.assertIn("1 evidence error(s)", res.stdout)

    # Row 9: no_material excluded via EITHER 02-wiki/log.md OR 01-raw/.manifest.json
    def test_row9_no_material_excluded_from_log_or_manifest(self):
        self.write_raw("2026-12-23-from-log.md", "Empty\n")
        self.write_raw("2026-12-23-from-manifest.md", "Empty\n")
        self.write_raw("2026-12-23-untracked.md", "Untracked\n")
        (self.root / "02-wiki" / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | no material: `01-raw/2026-12-23-from-log.md`\n",
            encoding="utf-8",
        )
        (self.root / "01-raw" / ".manifest.json").write_text(
            json.dumps(
                [{"source_path": "01-raw/2026-12-23-from-manifest.md", "hash": "0" * 64, "status": "no_material"}]
            ),
            encoding="utf-8",
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("2026-12-23-from-log.md", res.stdout)
        self.assertNotIn("2026-12-23-from-manifest.md", res.stdout)
        self.assertIn("- 01-raw/2026-12-23-untracked.md", res.stdout)

    def test_reingested_no_material_follows_current_manifest_status(self):
        self.write_raw("2026-12-23-reingested.md", "Now ingested.\n")
        (self.root / "02-wiki" / "log.md").write_text(
            "# Wiki 操作日志\n\n## [2026-12-23] ingest | no material: 01-raw/2026-12-23-reingested.md\n",
            encoding="utf-8",
        )
        (self.root / "01-raw" / ".manifest.json").write_text(
            json.dumps(
                [{"source_path": "01-raw/2026-12-23-reingested.md", "hash": "0" * 64, "status": "ingested"}]
            ),
            encoding="utf-8",
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        unreferenced_section = res.stdout.split("## Unreferenced raw files", 1)[1]
        self.assertIn("- 01-raw/2026-12-23-reingested.md", unreferenced_section)


class CoreEvidenceBehaviorTest(EvidenceTestCase):
    """Ported core fidelity, boundary, fence, status, escape, and CLI tests."""

    def test_number_and_date_boundaries_and_versions(self):
        self.write_raw(
            "2026-12-23-src.md",
            "Ghostty reached 142K stars. Uptime 95.5%. Release v2.1.80 on 2026-03-19. Rate 99.9%.\n",
        )
        body = (
            "Matches: v2.1.80 and 99.9%. Small ints 42 and 17 ignored.\n"
            "Mismatches: 42K, 5.5%, 2026-03, 99.9 %, and v3.4.5.\n"
        )
        self.write_wiki("02-concepts/b.md", make_page(body))
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        for expected in ("- 42K", "- 5.5%", "- 2026-03", "- 99.9 %", "- 3.4.5"):
            self.assertIn(expected, res.stdout)
        self.assertNotIn("- 2.1.80", res.stdout)
        self.assertNotIn("- 42\n", res.stdout)

    def test_status_block_fences_and_source_escape_or_missing(self):
        self.write_raw("2026-12-23-src.md", "Valid value 10,000.\n")
        (self.root / "outside.md").write_text("Outside 654K.\n", encoding="utf-8")
        body = (
            "Value 10,000.\n\n"
            "```text\n777K\n```\n"
            "~~~text\n888K\n~~~\n"
            "Inline `--limit 9000` ignored.\n\n"
            "> **Status: Outdated** (2026-07-23)\n"
            "> Superseded by 2026-07-18 report claiming 55K.\n"
        )
        self.write_wiki("02-concepts/ok.md", make_page(body))
        self.write_wiki("02-concepts/esc.md", make_page("654K", sources='["outside.md"]'))
        self.write_wiki("02-concepts/miss.md", make_page("654K", sources='["01-raw/nope.md"]'))
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertIn("0 fidelity suspect(s)", res.stdout)
        self.assertIn("source path escapes 01-raw/", res.stdout)
        self.assertIn("unresolvable source path", res.stdout)

    def test_cli_explicit_articles_and_skips_index_log(self):
        self.write_raw("2026-12-23-src.md", "Only 10,000 here.\n")
        self.write_wiki("02-concepts/a.md", make_page("Mentions 3,020."))
        with tempfile.TemporaryDirectory() as other_cwd:
            res = run_checker(
                self.root,
                "02-wiki/02-concepts/a.md",
                "02-wiki/log.md",
                "02-wiki/nope.md",
                cwd=other_cwd,
            )
        self.assertEqual(res.returncode, 0)
        self.assertIn("- 3,020", res.stdout)
        self.assertIn("skipping", res.stderr)
        self.assertIn("02-wiki/nope.md", res.stderr)

    def test_utf8_bom_raw_frontmatter_does_not_leak_into_body_evidence(self):
        raw_path = self.root / "01-raw" / "2026-12-23-bom.md"
        raw_path.write_bytes(
            "\ufeff---\ncreated: 2026-12-23\n---\nOnly body text here.\n".encode("utf-8")
        )
        self.write_wiki(
            "02-concepts/bom_check.md",
            make_page(
                "Claims date 2026-12-23 from body.",
                sources='["01-raw/2026-12-23-bom.md"]',
            ),
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertIn("- 2026-12-23", res.stdout)

    def test_unc_and_backslash_sources_rejected_before_resolve(self):
        from unittest import mock

        if str(SCRIPTS_DIR) not in sys.path:
            sys.path.insert(0, str(SCRIPTS_DIR))
        import check_evidence

        self.write_wiki(
            "02-concepts/unc.md",
            make_page(
                "Body 10,000.",
                sources='["\\\\\\\\server\\\\share\\\\a.md", "01-raw\\\\a.md", "01-raw/../outside.md"]',
            ),
        )
        article = self.root / "02-wiki" / "02-concepts" / "unc.md"
        orig_resolve = Path.resolve

        def guarded_resolve(path_self: Path, *args, **kwargs):
            s = str(path_self)
            if "server" in s or "outside.md" in s or "01-raw\\" in s:
                raise AssertionError(f"unsafe source reached Path.resolve(): {s}")
            return orig_resolve(path_self, *args, **kwargs)

        with mock.patch.object(Path, "resolve", guarded_resolve):
            result = check_evidence.check_article(article, self.root)
            refs = check_evidence.referenced_raws(self.root)
        self.assertEqual(len(result.errors), 3)
        self.assertTrue(all("source path escapes 01-raw/" in err for err in result.errors))
        self.assertEqual(refs, set())

    def test_normal_blockquote_quote_checked_and_fenced_no_material_ignored(self):
        self.write_raw(
            "2026-12-23-src.md",
            "原文写道：知识库应该像复利一样随时间持续累积。\n",
        )
        self.write_raw("2026-12-23-orphan.md", "Unreferenced.\n")
        (self.root / "02-wiki" / "log.md").write_text(
            "# Wiki 操作日志\n\n```markdown\n"
            "## [2026-12-23] ingest | no material: 01-raw/2026-12-23-orphan.md\n```\n",
            encoding="utf-8",
        )
        body = (
            "> 知识库应该像复利一样随时间持续累积\n\n"
            "> 这是完全虚构的一段超过八字的块引文\n"
        )
        self.write_wiki("02-concepts/q.md", make_page(body))
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("知识库应该像复利一样随时间持续累积", res.stdout)
        self.assertIn("- 这是完全虚构的一段超过八字的块引文", res.stdout)
        self.assertIn("- 01-raw/2026-12-23-orphan.md", res.stdout)

    def test_raw_markdown_link_is_unwrapped_for_verbatim_quote_matching(self):
        self.write_raw(
            "2026-12-23-src.md",
            "Think of fan wikis like [Tolkien Gateway](https://tolkiengateway.net/wiki/Main_Page) — thousands of pages.\n",
        )
        self.write_wiki(
            "02-concepts/quote_link.md",
            make_page('The author wrote "Think of fan wikis like Tolkien Gateway — thousands of pages".'),
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertIn("0 fidelity suspect(s)", res.stdout)

    def test_blockquote_strips_provenance_tags_and_enclosing_quotes(self):
        self.write_raw(
            "2026-12-23-src.md",
            "The wiki is a persistent, compounding artifact.\n"
            "知识库应该像复利一样随时间持续累积。\n",
        )
        body = (
            '> "The wiki is a persistent, compounding artifact." [extracted]\n\n'
            "> “知识库应该像复利一样随时间持续累积。” [extracted]\n\n"
            '> "This fabricated blockquote does not exist in raw." [extracted]\n'
        )
        self.write_wiki("05-sources/s.md", make_page(body, page_type="source"))
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("compounding artifact", res.stdout)
        self.assertNotIn("知识库应该像复利一样随时间持续累积", res.stdout)
        self.assertIn("- This fabricated blockquote does not exist in raw", res.stdout)
        self.assertIn("1 fidelity suspect(s)", res.stdout)

    def test_binary_image_in_sources_reports_evidence_error_without_crashing(self):
        self.write_raw("assets/images/photo.jpg", b"\xff\xd8\xff\xe0\x00\x10JFIF")
        self.write_wiki(
            "02-concepts/img_src.md",
            make_page("Image claim 10,000.", sources='["01-raw/assets/images/photo.jpg"]'),
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("Traceback", res.stderr)
        self.assertIn("unsupported source extension", res.stdout)
        self.assertIn("1 evidence error(s)", res.stdout)

    def test_archived_page_with_valid_md_or_pdf_source_is_still_checked(self):
        self.write_raw("2026-12-23-src.md", "Actual metric is 10,000.\n")
        self.write_raw("2026-12-23-paper.pdf", b"%PDF-1.4\n\xff\xfe")
        self.write_wiki(
            "02-concepts/archived_md.md",
            make_page(
                "Fabricated metric 99,999.",
                status="archived",
                sources='["01-raw/2026-12-23-src.md"]',
            ),
        )
        self.write_wiki(
            "05-sources/archived_pdf.md",
            make_page(
                "Archived PDF summary 42K.",
                page_type="source",
                status="archived",
                sources='["01-raw/2026-12-23-paper.pdf"]',
            ),
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertIn("- 99,999", res.stdout)
        self.assertIn("- 01-raw/2026-12-23-paper.pdf", res.stdout)
        self.assertIn("1 PDF manual review item(s)", res.stdout)

    def test_nested_raw_markdown_is_tolerated_by_evidence_checker(self):
        """check_evidence tolerates nested 01-raw/sub/*.md while verify_wiki enforces top-level or YYYY/ / YYYY/MM/ layout."""
        self.write_raw("sub/2026-12-23-nested.md", "Nested value 12,345.\n")
        self.write_wiki(
            "02-concepts/nested_ref.md",
            make_page(
                "Actual value 12,345. Unsupported value 98,765.",
                sources='["01-raw/sub/2026-12-23-nested.md"]',
            ),
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertIn("- 98,765", res.stdout)
        self.assertNotIn("- 12,345", res.stdout)
        self.assertIn("1 fidelity suspect(s)", res.stdout)
        self.assertIn("0 evidence error(s)", res.stdout)

    def test_bucketed_raw_referenced_and_unreferenced_detection(self):
        self.write_raw("2026/cited.md", "Bucketed metric 54,321.\n")
        self.write_raw("2026/05/cited.pdf", b"%PDF-1.4\n\xff\xfe")
        self.write_raw("2026/05/orphan.pdf", b"%PDF-1.4\n\xff\xfeorphan")
        self.write_wiki(
            "02-concepts/bucket_md.md",
            make_page(
                "Verified 54,321. Missing 11,111.",
                sources='["01-raw/2026/cited.md"]',
            ),
        )
        self.write_wiki(
            "05-sources/bucket_pdf.md",
            make_page(
                "Bucket PDF summary 42K.",
                page_type="source",
                sources='["01-raw/2026/05/cited.pdf"]',
            ),
        )
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        self.assertNotIn("- 54,321", res.stdout)
        self.assertIn("- 11,111", res.stdout)
        self.assertIn("- 01-raw/2026/05/cited.pdf", res.stdout)
        unref = res.stdout.split("## Unreferenced raw files", 1)[1]
        self.assertNotIn("01-raw/2026/cited.md", unref)
        self.assertNotIn("01-raw/2026/05/cited.pdf", unref)
        self.assertIn("- 01-raw/2026/05/orphan.pdf", unref)

    def test_hidden_trash_dir_in_raw_is_skipped(self):
        self.write_raw(".trash/deleted.md", "Should be skipped.\n")
        self.write_raw(".hidden.md", "Also skipped.\n")
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0)
        unref = res.stdout.split("## Unreferenced raw files", 1)[1]
        self.assertNotIn("deleted.md", unref)
        self.assertNotIn(".hidden.md", unref)

    @unittest.skipIf(sys.platform == "win32", "symlinks require elevated privileges on Windows")
    def test_symlinks_and_symlink_loops_in_raw_do_not_crash_or_misreport(self):
        self.write_raw("topic/orphan.md", "Normal misplaced raw.\n")
        (self.root / "01-raw" / "2026").symlink_to(self.root / "01-raw" / "assets")
        loop_link = self.root / "01-raw" / "loop.md"
        loop_link.symlink_to(loop_link)
        res = run_checker(self.root)
        self.assertEqual(res.returncode, 0, res.stderr)
        unref = res.stdout.split("## Unreferenced raw files", 1)[1]
        self.assertIn("- 01-raw/topic/orphan.md", unref)
        self.assertNotIn("01-raw/2026", unref)
        self.assertNotIn("01-raw/loop.md", unref)


if __name__ == "__main__":
    unittest.main()
