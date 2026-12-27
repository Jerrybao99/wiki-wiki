import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from wiki_common import (  # noqa: E402
    INBOX_DIR,
    INDEX_SECTIONS,
    OUTPUTS_DIR,
    PAGE_TYPES,
    RAW_DIR,
    REQUIRED_DIRS,
    TYPE_TO_DIR,
    WIKI_DIR,
    has_raw_symlink_component,
    is_valid_iso_date,
    is_valid_raw_source_path,
    iter_raw_files,
    parse_yaml_frontmatter,
    sha256_file,
    split_frontmatter,
    strip_fences,
    strip_translation_blocks,
)


class YamlSubsetParserTest(unittest.TestCase):
    def test_inline_and_multiline_lists_and_empty_keys(self):
        block = """
title: "概念_费曼学习法"
type: concept
summary: '一句话摘要'
tags: ["学习方法", "认知"]
aliases:
related:
  - "[[概念_主动回忆]]"
  - "[[概念_间隔重复|间隔重复]]"
sources:
  - "01-raw/2026-12-23-test.md"
reviewed: false
status: draft
created: 2026-12-23
updated: 2026-12-23
""".strip()
        data, errors = parse_yaml_frontmatter(block)
        self.assertEqual(errors, [])
        self.assertEqual(data["title"], "概念_费曼学习法")
        self.assertEqual(data["summary"], "一句话摘要")
        self.assertEqual(data["tags"], ["学习方法", "认知"])
        self.assertIsNone(data["aliases"])
        self.assertEqual(data["related"], ["[[概念_主动回忆]]", "[[概念_间隔重复|间隔重复]]"])
        self.assertEqual(data["sources"], ["01-raw/2026-12-23-test.md"])
        self.assertIs(data["reviewed"], False)
        self.assertEqual(data["created"], "2026-12-23")

    def test_booleans_distinguished_from_quoted_strings(self):
        block = """
flag_true: true
flag_false: False
str_true: "true"
str_false: 'false'
null_val: null
tilde_null: ~
str_null: "null"
""".strip()
        data, errors = parse_yaml_frontmatter(block)
        self.assertEqual(errors, [])
        self.assertIs(data["flag_true"], True)
        self.assertIs(data["flag_false"], False)
        self.assertEqual(data["str_true"], "true")
        self.assertIsInstance(data["str_true"], str)
        self.assertEqual(data["str_false"], "false")
        self.assertIsInstance(data["str_false"], str)
        self.assertIsNone(data["null_val"])
        self.assertIsNone(data["tilde_null"])
        self.assertEqual(data["str_null"], "null")

    def test_quotes_escapes_and_comments(self):
        block = r'''
# Full-line comment
title: "He said \"hello\" \\ # not a comment" # trailing comment
single: 'it''s # also not a comment' # another comment
url: "https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f#file-llm-wiki-md"
unquoted_url: https://example.com/page#anchor # comment after space
empty_key: # comment on empty key
inline_list: [alpha, "beta, gamma", 'delta''s', true, false] # list comment
'''.strip()
        data, errors = parse_yaml_frontmatter(block)
        self.assertEqual(errors, [])
        self.assertEqual(data["title"], 'He said "hello" \\ # not a comment')
        self.assertEqual(data["single"], "it's # also not a comment")
        self.assertIn("#file-llm-wiki-md", data["url"])
        self.assertEqual(data["unquoted_url"], "https://example.com/page#anchor")
        self.assertIsNone(data["empty_key"])
        self.assertEqual(data["inline_list"], ["alpha", "beta, gamma", "delta's", True, False])

    def test_unquoted_scalar_with_apostrophe_strips_inline_comment(self):
        data, errors = parse_yaml_frontmatter("summary: Karpathy's LLM Wiki idea # 行尾注释")
        self.assertEqual(errors, [])
        self.assertEqual(data["summary"], "Karpathy's LLM Wiki idea")

    def test_obsidian_rewritten_web_clipper_header(self):
        text = """---
source: "https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f#file-llm-wiki-md"
created: 2026-12-23
description: >
  A pattern for building personal
  knowledge bases using LLMs.
tags:
  - "ai"
  - "human"
aliases:
---

## LLM Wiki

Body text here.
"""
        fm, body, err = split_frontmatter(text)
        self.assertIsNone(err)
        self.assertIsNotNone(fm)
        data, errors = parse_yaml_frontmatter(fm or "")
        self.assertEqual(errors, [])
        self.assertEqual(data["tags"], ["ai", "human"])
        self.assertEqual(data["created"], "2026-12-23")
        self.assertIsNone(data["aliases"])
        self.assertIn("building personal knowledge bases", data["description"])
        self.assertIn("## LLM Wiki", body)

    def test_unquoted_wikilink_parses_as_nested_list_not_string(self):
        data, errors = parse_yaml_frontmatter("related: [[[概念_测试]]]")
        self.assertEqual(errors, [])
        self.assertEqual(data["related"], [[["概念_测试"]]])

    def test_malformed_frontmatter_reports_errors(self):
        _, _, err = split_frontmatter("---\ntitle: unclosed\nbody")
        self.assertIsNotNone(err)

        _, errs1 = parse_yaml_frontmatter('title: "unclosed')
        self.assertTrue(errs1)

        _, errs2 = parse_yaml_frontmatter("tags: [a, b")
        self.assertTrue(errs2)

        _, errs3 = parse_yaml_frontmatter("a: 1\na: 2")
        self.assertTrue(any("duplicate" in e for e in errs3))


class MarkdownAndHelpersTest(unittest.TestCase):
    def test_strip_translation_blocks_preserves_normal_quotes_and_fences(self):
        text = """
> Real quote at top of raw document.

> [!translation] 中文译文
> 这是译文中的 999K 和 2020-01-01，不应作为证据。
> 第二行译文。

Normal paragraph with 42K stars.

```markdown
> [!translation] inside code fence stays intact
```
"""
        stripped = strip_translation_blocks(text)
        self.assertIn("Real quote at top of raw document.", stripped)
        self.assertIn("Normal paragraph with 42K stars.", stripped)
        self.assertNotIn("这是译文中的 999K", stripped)
        self.assertIn("inside code fence stays intact", stripped)

    def test_strip_fences_handles_tilde_and_long_backticks(self):
        text = "keep 1\n~~~text\ndrop 2\n~~~\n````md\ndrop 3\n````\n    ```\n    keep 4\n"
        out = strip_fences(text)
        self.assertIn("keep 1", out)
        self.assertIn("keep 4", out)
        self.assertNotIn("drop 2", out)
        self.assertNotIn("drop 3", out)

    def test_iso_date_validation(self):
        self.assertTrue(is_valid_iso_date("2026-12-23"))
        self.assertFalse(is_valid_iso_date("2026-02-30"))
        self.assertFalse(is_valid_iso_date("2026-12"))
        self.assertFalse(is_valid_iso_date(20261223))

    def test_directory_ssot_constants_and_scheme_a_order(self):
        self.assertEqual((INBOX_DIR, RAW_DIR, WIKI_DIR, OUTPUTS_DIR), ("00-inbox", "01-raw", "02-wiki", "03-outputs"))
        self.assertEqual(PAGE_TYPES, ("overview", "concept", "entity", "comparison", "source"))
        self.assertEqual(
            list(TYPE_TO_DIR.values()),
            ["01-overview", "02-concepts", "03-entities", "04-comparisons", "05-sources"],
        )
        self.assertEqual(INDEX_SECTIONS, ("综述", "概念", "实体", "比较", "来源"))
        for subdir in TYPE_TO_DIR.values():
            self.assertIn(f"{WIKI_DIR}/{subdir}", REQUIRED_DIRS)

    def test_sha256_file_and_crlf_byte_fidelity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p_lf = Path(tmp) / "sample_lf.txt"
            p_lf.write_bytes(b"hello\n")
            self.assertEqual(
                sha256_file(p_lf),
                "5891b5b522d5df086d0ff0b110fbd9d21bb4fc7163af34d08286a2e846f6be03",
            )
            p_crlf = Path(tmp) / "sample_crlf.txt"
            p_crlf.write_bytes(b"hello\r\n")
            self.assertEqual(
                sha256_file(p_crlf),
                "cd2eca3535741f27a8ae40c31b0c41d4057a7a7b912b33b9aed86485d1c84676",
            )

    def test_bom_frontmatter_and_manifest_parsing(self):
        from wiki_common import load_manifest, parse_yaml_frontmatter, split_frontmatter, configure_stdio
        import io
        from contextlib import redirect_stdout

        fm, body, err = split_frontmatter("\ufeff---\ntitle: \"BOM\"\n---\r\n正文\r\n")
        self.assertIsNone(err)
        self.assertEqual(fm, 'title: "BOM"')
        self.assertEqual(body, "正文\n")
        data, errs = parse_yaml_frontmatter(fm)
        self.assertEqual(errs, [])
        self.assertEqual(data["title"], "BOM")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw_dir = root / RAW_DIR
            raw_dir.mkdir(parents=True)
            (raw_dir / ".manifest.json").write_bytes(b'\xef\xbb\xbf[{"source_path": "01-raw/a.md"}]\n')
            entries, merr = load_manifest(root)
            self.assertIsNone(merr)
            self.assertEqual(entries, [{"source_path": "01-raw/a.md"}])

            (raw_dir / ".manifest.json").write_bytes(b"\xff\xfe\x00\x00")
            entries2, merr2 = load_manifest(root)
            self.assertIsNone(entries2)
            self.assertIsNotNone(merr2)

        buf = io.StringIO()
        with redirect_stdout(buf):
            configure_stdio()
            print("中文—✓")
        self.assertEqual(buf.getvalue(), "中文—✓\n")

    def test_is_valid_raw_source_path(self):
        valid_paths = (
            "01-raw/top.md",
            "01-raw/paper.PDF",
            "01-raw/2026/year.md",
            "01-raw/2026/01/jan.md",
            "01-raw/2026/12/dec.pdf",
        )
        for path in valid_paths:
            with self.subTest(valid=path):
                self.assertTrue(is_valid_raw_source_path(path))

        invalid_paths = (
            None,
            "02-wiki/a.md",
            "01-raw/./x.md",
            "01-raw//x.md",
            "01-raw\\x.md",
            "01-raw/2026\\x.md",
            "01-raw/x.md\x00",
            "01-raw/x.md\n",
            "01-raw/2026\n/x.md",
            "01-raw/2026/12\n/x.md",
            "01-raw/\uff12\uff10\uff12\uff16/x.md",
            "01-raw/2026/\uff10\uff11/x.md",
            "01-raw/2026/00/x.md",
            "01-raw/2026/13/x.md",
            "01-raw/2026/1/x.md",
            "01-raw/26/x.md",
            "01-raw/2026/01/sub/x.md",
            "01-raw/.hidden.md",
            "01-raw/2026/.hidden.md",
            "01-raw/.md",
            "01-raw/assets/x.md",
            "01-raw/assets/images/x.png",
            "01-raw/references/x.md",
            "01-raw/x.txt",
            "01-raw/../x.md",
            "01-raw/2026/../x.md",
        )
        for path in invalid_paths:
            with self.subTest(invalid=path):
                self.assertFalse(is_valid_raw_source_path(path))  # type: ignore[arg-type]

    def test_iter_raw_files_skips_assets_and_hidden_but_reports_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(iter_raw_files(root), ([], []))

            files = (
                "01-raw/top.md",
                "01-raw/2026/year.md",
                "01-raw/2026/05/month.pdf",
                "01-raw/assets/ignored.md",
                "01-raw/.trash/ignored.md",
                "01-raw/.hidden.md",
                "01-raw/references/bad.md",
                "01-raw/2026/13/bad-month.md",
                "01-raw/2026/05/notes.txt",
            )
            for rel in files:
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("content\n", encoding="utf-8")

            if sys.platform != "win32":
                sym = root / "01-raw" / "sym.md"
                sym.symlink_to(root / "01-raw" / "top.md")

            valid, invalid = iter_raw_files(root)
            self.assertEqual(
                [p.relative_to(root).as_posix() for p in valid],
                [
                    "01-raw/2026/05/month.pdf",
                    "01-raw/2026/year.md",
                    "01-raw/top.md",
                ],
            )
            expected_invalid = [
                "01-raw/2026/13/bad-month.md",
                "01-raw/references/bad.md",
            ]
            if sys.platform != "win32":
                expected_invalid.append("01-raw/sym.md")
            self.assertEqual(
                [p.relative_to(root).as_posix() for p in invalid],
                sorted(expected_invalid),
            )

    @unittest.skipIf(sys.platform == "win32", "symlinks require elevated privileges on Windows")
    def test_has_raw_symlink_component_and_iter_raw_dir_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assets = root / "01-raw" / "assets"
            assets.mkdir(parents=True)
            secret = assets / "secret.md"
            secret.write_text("secret\n", encoding="utf-8")

            # Symlinked year-bucket dir pointing to assets/
            year_link = root / "01-raw" / "2026"
            year_link.symlink_to(assets)
            # Symlinked file inside 01-raw/
            file_link = root / "01-raw" / "link.md"
            file_link.symlink_to(secret)
            # Normal file
            normal = root / "01-raw" / "normal.md"
            normal.write_text("ok\n", encoding="utf-8")

            self.assertTrue(has_raw_symlink_component(root, "01-raw/2026/secret.md"))
            self.assertTrue(has_raw_symlink_component(root, "01-raw/link.md"))
            self.assertFalse(has_raw_symlink_component(root, "01-raw/normal.md"))

            valid, invalid = iter_raw_files(root)
            self.assertEqual([p.relative_to(root).as_posix() for p in valid], ["01-raw/normal.md"])
            self.assertEqual(
                [p.relative_to(root).as_posix() for p in invalid],
                ["01-raw/2026", "01-raw/link.md"],
            )

        with tempfile.TemporaryDirectory() as tmp2:
            root2 = Path(tmp2)
            ext = root2 / "ext_raw"
            ext.mkdir()
            (ext / "a.md").write_text("x\n", encoding="utf-8")
            (root2 / "01-raw").symlink_to(ext)
            self.assertTrue(has_raw_symlink_component(root2, "01-raw/a.md"))
            valid2, invalid2 = iter_raw_files(root2)
            self.assertEqual(valid2, [])
            self.assertEqual([p.relative_to(root2).as_posix() for p in invalid2], ["01-raw"])


if __name__ == "__main__":
    unittest.main()
