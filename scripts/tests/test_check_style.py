#!/usr/bin/env python3
"""Unit tests for scripts/check_style.py."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check_style  # noqa: E402


def _write(root: Path, rel: str, content: str) -> Path:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


def _clean_wiki_page(
    *,
    title: str = "概念_这是一个超过二十字的完整文件名标题示例",
    status: str = "draft",
    reviewed: str = "false",
    body: str = "## 定义 [coverage: high]\n\n一段干净的正文。\n",
) -> str:
    return (
        "---\n"
        f'title: "{title}"\n'
        "type: concept\n"
        'summary: "摘要"\n'
        'tags: ["测试"]\n'
        "aliases: []\n"
        f"status: {status}\n"
        f"reviewed: {reviewed}\n"
        'sources: ["01-raw/2026-12-24-demo.md"]\n'
        "created: 2026-12-24\n"
        "updated: 2026-12-24\n"
        "---\n"
        "\n"
        f"# {title}\n"
        "\n"
        f"{body}"
    )


class TestCheckStyle(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _rules(self, rel: str, content: str) -> list[str]:
        path = _write(self.root, rel, content)
        res = check_style.check_file(path, self.root)
        return [issue.rule for issue in res.issues]

    def test_clean_wiki_page_passes_with_zero_issues(self) -> None:
        body = (
            "## 定义 [coverage: high]\n\n"
            "正文段落包含 [[概念_关联]] 与嵌入 ![[论文.pdf#page=3]]。\n\n"
            "- 一级条目\n"
            "\t- 二级条目\n\n"
            "| 维度 | 对象 A |\n"
            "| :-- | :--: |\n"
            "| 速度 | 快 |\n\n"
            "```python\n"
            "#### 注释不是标题\n"
            "[[不检查代码里的#锚点]]\n"
            "```\n\n"
            "> 单行引用不要求尾随空格\n\n"
            "> [!contradiction] A vs B\n"
            "> 第一行正文  \n"
            "> 第二行正文\n\n"
            "> 段落一\n"
            ">\n"
            "> 段落二\n"
        )
        self.assertEqual(self._rules("02-wiki/02-concepts/demo.md", _clean_wiki_page(body=body)), [])

    def test_exemptions_for_raw_inbox_index_log_archived_superseded(self) -> None:
        bad = "#### 超深标题。\n```\n"
        for rel in (
            "01-raw/2026-12-24-src.md",
            "00-inbox/clip.md",
            "02-wiki/index.md",
            "02-wiki/log.md",
        ):
            path = _write(self.root, rel, bad)
            res = check_style.check_file(path, self.root)
            self.assertIsNotNone(res.skipped_reason, rel)
            self.assertEqual(res.issues, [], rel)

        for status in ("archived", "superseded"):
            path = _write(
                self.root,
                f"02-wiki/02-concepts/{status}.md",
                _clean_wiki_page(status=status, body="#### 超深标题。\n"),
            )
            res = check_style.check_file(path, self.root)
            self.assertEqual(res.skipped_reason, f"status={status} exempt")
            self.assertEqual(res.issues, [])

    def test_trailing_newline_and_frontmatter_blank_line(self) -> None:
        content = _clean_wiki_page().replace("---\n\n#", "---\n#").rstrip("\n")
        rules = self._rules("02-wiki/02-concepts/no_blank.md", content)
        self.assertIn("trailing-newline", rules)
        self.assertIn("frontmatter-blank-line", rules)

    def test_heading_rules(self) -> None:
        body = (
            "# 第二个一级标题\n\n"
            "## 这是一个确实超过二十个字符的二级小节标题测试 [coverage: medium]\n\n"
            "### 结尾带句号。\n\n"
            "#### 四级标题\n"
        )
        rules = self._rules("02-wiki/02-concepts/headings.md", _clean_wiki_page(body=body))
        self.assertEqual(
            rules,
            ["h1-count", "heading-length", "heading-trailing-period", "heading-depth"],
        )

    def test_hr_rules_and_marp_exemption(self) -> None:
        body = "正文紧贴分隔线\n---\n\n---\n\n---\n\n---\n"
        rules = self._rules("02-wiki/02-concepts/hrs.md", _clean_wiki_page(body=body))
        self.assertIn("hr-missing-blank-before", rules)
        self.assertIn("hr-count", rules)

        marp = (
            "---\n"
            'title: "这是一个超过二十个字的幻灯片标题"\n'
            "type: output\n"
            "marp: true\n"
            "created: 2026-12-24\n"
            "---\n\n"
            "# 第一页超过二十个字的封面主标题\n\n"
            "---\n\n"
            "# 第二页标题\n\n"
            "---\n\n"
            "---\n\n"
            "---\n"
        )
        self.assertEqual(self._rules("03-outputs/slides/deck.md", marp), [])

    def test_outputs_h1_length_checked_when_non_marp(self) -> None:
        doc = (
            "---\n"
            'title: "超长报告标题"\n'
            "type: output\n"
            "created: 2026-12-24\n"
            "---\n\n"
            "# 这是一个明确超过二十个字符的非演示文稿主标题\n\n"
            "正文。\n"
        )
        self.assertEqual(self._rules("03-outputs/2026-12-24-report.md", doc), ["heading-length"])

    def test_fence_table_list_and_anchor_rules(self) -> None:
        body = (
            "## 小节 [coverage: low]\n\n"
            "```\n"
            "plain code\n"
            "```\n\n"
            "| A | B |\n"
            "| --- | :-- |\n"
            "| 1 | 2 |\n\n"
            "- 一级\n"
            "  - 二级用空格\n"
            "\t\t- 三级过深\n\n"
            "参考 [[概念_测试#小节]] 与 [[概念_测试#小节|显示名]]，忽略 `[[行内代码#不算]]`。\n"
        )
        rules = self._rules("02-wiki/02-concepts/blocks.md", _clean_wiki_page(body=body))
        self.assertEqual(
            rules,
            [
                "fence-no-lang",
                "table-alignment",
                "list-indent-style",
                "list-depth",
                "wikilink-section-anchor",
                "wikilink-section-anchor",
            ],
        )

    def test_blockquote_hard_break_rules(self) -> None:
        body = (
            "## 引文 [coverage: high]\n\n"
            "> 第一行没加两空格\n"
            "> 第二行是末行不要求\n\n"
            "> [!note] 标题行不要求\n"
            "> Callout 第一行漏空格\n"
            "> Callout 第二行\n\n"
            "> - 引用内列表项一\n"
            "> - 引用内列表项二\n"
        )
        rules = self._rules("02-wiki/02-concepts/quotes.md", _clean_wiki_page(body=body))
        self.assertEqual(rules, ["blockquote-hard-break", "blockquote-hard-break"])

    def test_cli_separates_reviewed_and_always_exits_zero(self) -> None:
        _write(
            self.root,
            "02-wiki/02-concepts/unrev.md",
            _clean_wiki_page(reviewed="false", body="## 小节\n\n```\ncode\n```\n"),
        )
        _write(
            self.root,
            "02-wiki/02-concepts/rev.md",
            _clean_wiki_page(reviewed="true", body="## 小节\n\n```\ncode\n```\n"),
        )
        _write(
            self.root,
            "03-outputs/2026-12-24-out.md",
            "# 短标题\n\n```\ncode\n```\n",
        )
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = check_style.main(["--root", str(self.root)])
        out = buf.getvalue()
        self.assertEqual(rc, 0)
        self.assertIn("## Unreviewed wiki pages", out)
        self.assertIn("02-wiki/02-concepts/unrev.md", out)
        self.assertIn("## Reviewed wiki pages", out)
        self.assertIn("02-wiki/02-concepts/rev.md", out)
        self.assertNotIn("03-outputs/2026-12-24-out.md", out)

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = check_style.main(["--root", str(self.root), "--include-outputs"])
        self.assertEqual(rc2, 0)
        self.assertIn("03-outputs/2026-12-24-out.md", buf2.getvalue())

    def test_only_reviewed_false_is_auto_fix_bucket(self) -> None:
        cases = (
            ("false", "unreviewed"),
            ('"true"', "reviewed"),
            ("null", "reviewed"),
            (None, "reviewed"),
        )
        for idx, (reviewed_val, expected_bucket) in enumerate(cases):
            content = _clean_wiki_page(reviewed="false")
            if reviewed_val is None:
                content = content.replace("reviewed: false\n", "")
            else:
                content = content.replace("reviewed: false\n", f"reviewed: {reviewed_val}\n")
            path = _write(self.root, f"02-wiki/02-concepts/rev_case_{idx}.md", content)
            res = check_style.check_file(path, self.root)
            self.assertEqual(res.bucket, expected_bucket, f"reviewed={reviewed_val!r}")


if __name__ == "__main__":
    unittest.main()
