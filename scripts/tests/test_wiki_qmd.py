import json
import os
import sqlite3
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
CLI_SCRIPT = SCRIPTS_DIR / "wiki_qmd.py"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import qmd_env  # noqa: E402
from wiki_common import RAW_DIR, TYPE_TO_DIR, WIKI_DIR  # noqa: E402


def _make_executable(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _create_sqlite_db(
    db_path: Path,
    docs: list[tuple[str, str, str, int]],
    vectors: list[tuple[str, int, str, int]] | None = None,
) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS documents ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, collection TEXT NOT NULL, "
            "path TEXT NOT NULL, title TEXT NOT NULL, hash TEXT NOT NULL, "
            "created_at TEXT NOT NULL, modified_at TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS content_vectors ("
            "hash TEXT NOT NULL, seq INTEGER NOT NULL DEFAULT 0, pos INTEGER NOT NULL DEFAULT 0, "
            "model TEXT NOT NULL, embed_fingerprint TEXT NOT NULL DEFAULT '', "
            "total_chunks INTEGER NOT NULL DEFAULT 1, embedded_at TEXT NOT NULL, PRIMARY KEY (hash, seq))"
        )
        for col, path, h, active in docs:
            conn.execute(
                "INSERT INTO documents (collection, path, title, hash, created_at, modified_at, active) "
                "VALUES (?, ?, ?, ?, '2026-12-23', '2026-12-23', ?)",
                (col, path, path, h, active),
            )
        for h, seq, model, total_chunks in vectors or []:
            conn.execute(
                "INSERT INTO content_vectors (hash, seq, model, total_chunks, embedded_at) "
                "VALUES (?, ?, ?, ?, '2026-12-23')",
                (h, seq, model, total_chunks),
            )
        conn.commit()
    finally:
        conn.close()


class QmdEnvUnitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / WIKI_DIR).mkdir()
        (self.root / RAW_DIR).mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_ssot_wiki_glob_and_declarative_index_yml(self):
        expected_glob = "{" + ",".join(TYPE_TO_DIR.values()) + "}/**/*.md"
        self.assertEqual(qmd_env.wiki_glob_pattern(), expected_glob)

        yml = qmd_env.render_index_yml(self.root)
        self.assertIn(qmd_env.EMBED_MODEL_URI, yml)
        self.assertIn("Qwen3-Embedding-0.6B-Q8_0.gguf", yml)
        self.assertIn(expected_glob, yml)
        self.assertIn(f"pattern: {json.dumps(qmd_env.RAW_PATTERN)}", yml)
        self.assertIn("includeByDefault: false", yml)
        self.assertIn(json.dumps(str((self.root / WIKI_DIR).resolve()), ensure_ascii=False), yml)
        self.assertIn(json.dumps(str((self.root / RAW_DIR).resolve()), ensure_ascii=False), yml)
        self.assertTrue(qmd_env.index_yml_matches(yml, qmd_env.expected_snapshot(self.root)))

    def test_raw_pattern_upgrade_marks_legacy_index_stale(self):
        expected_raw = "{*.[mM][dD],[0-9][0-9][0-9][0-9]/*.[mM][dD],[0-9][0-9][0-9][0-9]/{0[1-9],1[0-2]}/*.[mM][dD]}"
        self.assertEqual(qmd_env.RAW_PATTERN, expected_raw)

        snap = qmd_env.expected_snapshot(self.root)
        yml = qmd_env.render_index_yml(self.root)
        self.assertTrue(qmd_env.index_yml_matches(yml, snap))

        legacy_yml = yml.replace(json.dumps(expected_raw), '"*.md"')
        self.assertNotEqual(legacy_yml, yml)
        self.assertFalse(qmd_env.index_yml_matches(legacy_yml, snap))

        paths = qmd_env.qmd_paths(self.root)
        fake_node = _make_executable(self.root / "fake-node", "#!/bin/sh\n")
        _make_executable(paths.qmd_bin, "#!/bin/sh\n")
        qmd_env.write_runtime(paths, str(fake_node), "24.0.0", "137")
        paths.config_yml.parent.mkdir(parents=True, exist_ok=True)
        paths.config_yml.write_text(legacy_yml, encoding="utf-8")
        st = qmd_env.inspect_state(self.root, probe_node_fn=lambda _: ("24.0.0", 24, "137"))
        self.assertEqual(st.state, qmd_env.InstallState.STALE_CONFIG)

    def test_windows_paths_yaml_roundtrip_and_bom_tolerance(self):
        for win_root in (
            r"C:\Users\张 三\My Wiki",
            r"D:\notes\测试 #1",
            r"C:\Users\abc\A&B",
        ):
            snap = {
                "embed_model": qmd_env.EMBED_MODEL_URI,
                "wiki_path": win_root + r"\02-wiki",
                "wiki_pattern": qmd_env.wiki_glob_pattern(),
                "raw_path": win_root + r"\01-raw",
                "raw_pattern": qmd_env.RAW_PATTERN,
            }
            yml = (
                f"models:\r\n  embed: {json.dumps(snap['embed_model'])}\r\n"
                f"collections:\r\n"
                f"  wiki:\r\n"
                f"    path: {json.dumps(snap['wiki_path'], ensure_ascii=False)}\r\n"
                f"    pattern: {json.dumps(snap['wiki_pattern'])}\r\n"
                f"  raw:\r\n"
                f"    path: {json.dumps(snap['raw_path'], ensure_ascii=False)}\r\n"
                f"    pattern: {json.dumps(snap['raw_pattern'])}\r\n"
                f"    includeByDefault: false\r\n"
            )
            self.assertTrue(qmd_env.index_yml_matches(yml, snap), win_root)

        paths = qmd_env.qmd_paths(self.root)
        paths.qmd_dir.mkdir(parents=True, exist_ok=True)
        paths.runtime_json.write_bytes(
            ('\ufeff{"node_path": "n", "node_abi": "137"}\n').encode("utf-8")
        )
        rt = qmd_env.read_runtime(paths)
        self.assertEqual(rt, {"node_path": "n", "node_abi": "137"})

    def test_build_qmd_env_isolation_and_force_cpu(self):
        paths = qmd_env.qmd_paths(self.root)
        dirty_env = {
            "PATH": "/usr/bin",
            "INDEX_PATH": "/tmp/evil.sqlite",
            "XDG_CONFIG_HOME": "/tmp/host-config",
            "XDG_CACHE_HOME": "/tmp/host-cache",
            "QMD_CONFIG_DIR": "/tmp/host-qmd",
        }
        iso = qmd_env.build_qmd_env(paths, dirty_env)
        self.assertNotIn("INDEX_PATH", iso)
        self.assertNotIn("XDG_CONFIG_HOME", iso)
        self.assertEqual(iso["QMD_CONFIG_DIR"], str(paths.config_dir))
        self.assertEqual(iso["XDG_CACHE_HOME"], str(paths.cache_dir))
        self.assertEqual(iso["npm_config_cache"], str(paths.npm_cache_dir))
        self.assertNotIn("QMD_FORCE_CPU", iso)

        cpu = qmd_env.build_qmd_env(paths, dirty_env, force_cpu=True)
        self.assertEqual(cpu["QMD_FORCE_CPU"], "1")

    def test_model_cache_precheck_ignores_etag_and_matches_prefixed_gguf(self):
        models_dir = qmd_env.qmd_paths(self.root).models_dir
        models_dir.mkdir(parents=True)
        self.assertFalse(qmd_env.has_any_gguf(models_dir))

        # .etag sidecar alone must NOT count as cached GGUF
        (models_dir / "Qwen3-Embedding-0.6B-Q8_0.gguf.etag").write_text("etag", encoding="utf-8")
        self.assertFalse(qmd_env.has_any_gguf(models_dir))
        self.assertEqual(
            qmd_env.missing_models(models_dir, qmd_env.required_model_uris("vsearch")),
            ["Qwen3-Embedding-0.6B-Q8_0.gguf", "qmd-query-expansion-1.7B-q4_k_m.gguf"],
        )

        # Prefixed .gguf files satisfy embed + generate (vsearch & query --no-rerank)
        (models_dir / "hf_Qwen_Qwen3-Embedding-0.6B-Q8_0.gguf").write_bytes(b"GGUF")
        self.assertTrue(qmd_env.has_any_gguf(models_dir))
        self.assertEqual(
            qmd_env.missing_models(models_dir, qmd_env.required_model_uris("vsearch")),
            ["qmd-query-expansion-1.7B-q4_k_m.gguf"],
        )
        (models_dir / "hf_tobil_qmd-query-expansion-1.7B-q4_k_m.gguf").write_bytes(b"GGUF")
        self.assertEqual(qmd_env.missing_models(models_dir, qmd_env.required_model_uris("vsearch")), [])
        self.assertEqual(
            qmd_env.missing_models(models_dir, qmd_env.required_model_uris("query", no_rerank=True)),
            [],
        )
        self.assertEqual(
            qmd_env.missing_models(models_dir, qmd_env.required_model_uris("query")),
            ["qwen3-reranker-0.6b-q8_0.gguf"],
        )

    def test_five_state_machine_transitions(self):
        paths = qmd_env.qmd_paths(self.root)
        fake_node = _make_executable(self.root / "fake-node", "#!/bin/sh\n")

        # 1. NOT_INSTALLED
        st = qmd_env.inspect_state(self.root)
        self.assertEqual(st.state, qmd_env.InstallState.NOT_INSTALLED)

        # 2. INCOMPLETE: missing config, missing runtime, abi mismatch
        _make_executable(paths.qmd_bin, "#!/bin/sh\n")
        self.assertEqual(qmd_env.inspect_state(self.root).state, qmd_env.InstallState.INCOMPLETE)

        qmd_env.write_index_yml(paths)
        self.assertEqual(qmd_env.inspect_state(self.root).reason, "missing_runtime")

        qmd_env.write_runtime(paths, str(fake_node), "24.0.0", "137")
        st_abi = qmd_env.inspect_state(self.root, probe_node_fn=lambda _: ("25.0.0", 25, "141"))
        self.assertEqual(st_abi.state, qmd_env.InstallState.INCOMPLETE)
        self.assertEqual(st_abi.reason, "abi_mismatch")

        ok_probe = lambda _: ("24.0.0", 24, "137")

        # 3. STALE_CONFIG when index.yml drifts
        paths.config_yml.write_text("collections: {}\n", encoding="utf-8")
        self.assertEqual(
            qmd_env.inspect_state(self.root, probe_node_fn=ok_probe).state,
            qmd_env.InstallState.STALE_CONFIG,
        )

        # Restore valid index.yml -> 4. NEEDS_EMBED (missing DB, then 0 vectors, then pending doc)
        qmd_env.write_index_yml(paths)
        self.assertEqual(
            qmd_env.inspect_state(self.root, probe_node_fn=ok_probe).reason,
            "missing_db",
        )

        concept_dir = TYPE_TO_DIR["concept"]
        _create_sqlite_db(paths.sqlite_db, [("wiki", f"{concept_dir}/a.md", "h1", 1)], [])
        self.assertEqual(
            qmd_env.inspect_state(self.root, probe_node_fn=ok_probe).reason,
            "no_vectors",
        )

        # Partial chunks (1 of 2) -> still NEEDS_EMBED
        paths.sqlite_db.unlink()
        _create_sqlite_db(
            paths.sqlite_db,
            [("wiki", f"{concept_dir}/a.md", "h1", 1), ("wiki", f"{concept_dir}/b.md", "h2", 1)],
            [("h1", 0, qmd_env.EMBED_MODEL_URI, 1)],
        )
        st_pend = qmd_env.inspect_state(self.root, probe_node_fn=ok_probe)
        self.assertEqual(st_pend.state, qmd_env.InstallState.NEEDS_EMBED)
        self.assertEqual(st_pend.db.pending_embed, 1)

        # 5. READY when all active docs embedded
        paths.sqlite_db.unlink()
        _create_sqlite_db(
            paths.sqlite_db,
            [("wiki", f"{concept_dir}/a.md", "h1", 1), ("raw", "src.md", "h2", 1)],
            [("h1", 0, qmd_env.EMBED_MODEL_URI, 1), ("h2", 0, qmd_env.EMBED_MODEL_URI, 1)],
        )
        st_ready = qmd_env.inspect_state(self.root, probe_node_fn=ok_probe)
        self.assertEqual(st_ready.state, qmd_env.InstallState.READY)
        self.assertEqual(st_ready.db.collections, {"wiki": 1, "raw": 1})

        # QMD-reformatted YAML (unquoted paths/embed + extra generate/rerank keys) stays READY
        snap = qmd_env.expected_snapshot(self.root)
        reformatted = (
            "global_context: LLM Wiki\n"
            "models:\n"
            f"  embed: {snap['embed_model']}\n"
            f"  generate: {qmd_env.GENERATE_MODEL_URI}\n"
            f"  rerank: {qmd_env.RERANK_MODEL_URI}\n"
            "collections:\n"
            "  wiki:\n"
            f"    path: {snap['wiki_path']}\n"
            f"    pattern: \"{snap['wiki_pattern']}\"\n"
            "  raw:\n"
            f"    path: {snap['raw_path']}\n"
            f"    pattern: \"{snap['raw_pattern']}\"\n"
            "    includeByDefault: false\n"
        )
        paths.config_yml.write_text(reformatted, encoding="utf-8")
        self.assertEqual(
            qmd_env.inspect_state(self.root, probe_node_fn=ok_probe).state,
            qmd_env.InstallState.READY,
        )

        # Removing includeByDefault: false must trigger STALE_CONFIG
        paths.config_yml.write_text(reformatted.replace("    includeByDefault: false\n", ""), encoding="utf-8")
        self.assertEqual(
            qmd_env.inspect_state(self.root, probe_node_fn=ok_probe).state,
            qmd_env.InstallState.STALE_CONFIG,
        )


class WikiQmdCliStubTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        (self.root / WIKI_DIR).mkdir()
        (self.root / RAW_DIR).mkdir()
        self.bin_dir = Path(self.tmp.name) / "bin"
        self.bin_dir.mkdir()
        self.log_file = Path(self.tmp.name) / "calls.jsonl"
        self.fake_home = Path(self.tmp.name) / "home"
        self.fake_home.mkdir()
        self._install_stubs(node_version="24.2.0", node_abi="137")

    def tearDown(self):
        self.tmp.cleanup()

    def _install_stubs(
        self,
        *,
        node_version: str,
        node_abi: str,
        extra_behavior: str = "",
        npm_extra_behavior: str = "",
    ) -> None:
        node_stub = f"""#!{sys.executable}
import json, os, sys
for _s in (sys.stdout, sys.stderr):
    _r = getattr(_s, "reconfigure", None)
    if callable(_r):
        _r(encoding="utf-8", errors="replace")
if len(sys.argv) >= 2 and sys.argv[1] == "-p":
    print(json.dumps({{"v": "{node_version}", "m": "{node_abi}"}}))
    sys.exit(0)
rec = {{
    "tool": "node_qmd",
    "argv": sys.argv[1:],
    "env": {{
        "QMD_CONFIG_DIR": os.environ.get("QMD_CONFIG_DIR"),
        "XDG_CACHE_HOME": os.environ.get("XDG_CACHE_HOME"),
        "XDG_CONFIG_HOME": os.environ.get("XDG_CONFIG_HOME"),
        "INDEX_PATH": os.environ.get("INDEX_PATH"),
        "QMD_FORCE_CPU": os.environ.get("QMD_FORCE_CPU"),
    }},
}}
with open({str(self.log_file)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(rec) + "\\n")
{extra_behavior}
print("stub-qmd-ok:" + " ".join(sys.argv[2:]))
"""
        npm_stub = f"""#!{sys.executable}
import json, os, pathlib, sys
rec = {{
    "tool": "npm",
    "argv": sys.argv[1:],
    "env": {{"npm_config_cache": os.environ.get("npm_config_cache")}},
}}
with open({str(self.log_file)!r}, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(rec) + "\\n")
{npm_extra_behavior}
if len(sys.argv) >= 2 and sys.argv[1] == "install" and "--prefix" in sys.argv:
    prefix = pathlib.Path(sys.argv[sys.argv.index("--prefix") + 1])
    qbin = prefix / "node_modules" / "@tobilu" / "qmd" / "bin" / "qmd"
    qbin.parent.mkdir(parents=True, exist_ok=True)
    qbin.write_text("// stub qmd\\n", encoding="utf-8")
"""
        if sys.platform == "win32":
            node_py = self.bin_dir / "_node_stub.py"
            npm_py = self.bin_dir / "_npm_stub.py"
            node_py.write_text(node_stub, encoding="utf-8")
            npm_py.write_text(npm_stub, encoding="utf-8")
            (self.bin_dir / "node.cmd").write_text(
                f'@echo off\r\n"{sys.executable}" "{node_py}" %*\r\n',
                encoding="utf-8",
                newline="",
            )
            (self.bin_dir / "npm.cmd").write_text(
                f'@echo off\r\n"{sys.executable}" "{npm_py}" %*\r\n',
                encoding="utf-8",
                newline="",
            )
        else:
            _make_executable(self.bin_dir / "node", node_stub)
            _make_executable(self.bin_dir / "npm", npm_stub)

    def _stub_node_bin(self) -> Path:
        return self.bin_dir / ("node.cmd" if sys.platform == "win32" else "node")

    def _run_cli(self, *args: str, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        env = {
            "PATH": str(self.bin_dir),
            "HOME": str(self.fake_home),
            "INDEX_PATH": "/tmp/leaked.sqlite",
            "XDG_CONFIG_HOME": str(self.fake_home / ".config"),
            "XDG_CACHE_HOME": str(self.fake_home / ".cache"),
        }
        if sys.platform == "win32":
            for key in ("SYSTEMROOT", "COMSPEC", "PATHEXT", "WINDIR", "TEMP", "TMP", "USERPROFILE"):
                if key in os.environ:
                    env[key] = os.environ[key]
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(CLI_SCRIPT), "--root", str(self.root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
        )

    def _calls(self) -> list[dict]:
        if not self.log_file.is_file():
            return []
        return [json.loads(line) for line in self.log_file.read_text(encoding="utf-8").splitlines() if line.strip()]

    def _seed_ready_install(self, *, docs=None, vectors=None, models=None) -> qmd_env.QmdPaths:
        paths = qmd_env.qmd_paths(self.root)
        _make_executable(paths.qmd_bin, "// stub\n")
        qmd_env.write_index_yml(paths)
        qmd_env.write_runtime(paths, str(self._stub_node_bin()), "24.2.0", "137")
        if paths.sqlite_db.exists():
            paths.sqlite_db.unlink()
        concept_dir = TYPE_TO_DIR["concept"]
        _create_sqlite_db(
            paths.sqlite_db,
            docs if docs is not None else [("wiki", f"{concept_dir}/a.md", "h1", 1)],
            vectors if vectors is not None else [("h1", 0, qmd_env.EMBED_MODEL_URI, 1)],
        )
        if paths.models_dir.is_dir():
            for existing in paths.models_dir.iterdir():
                if existing.is_file():
                    existing.unlink()
        paths.models_dir.mkdir(parents=True, exist_ok=True)
        for name in (models if models is not None else [
            "hf_Qwen_Qwen3-Embedding-0.6B-Q8_0.gguf",
            "hf_tobil_qmd-query-expansion-1.7B-q4_k_m.gguf",
            "hf_ggml-org_qwen3-reranker-0.6b-q8_0.gguf",
        ]):
            (paths.models_dir / name).write_bytes(b"GGUF")
        return paths

    def test_not_installed_sync_skips_status_ok_and_search_refuses(self):
        r_sync = self._run_cli("sync")
        self.assertEqual(r_sync.returncode, 0, r_sync.stderr)
        self.assertIn("[qmd:skip]", r_sync.stdout)
        self.assertEqual(self._calls(), [])

        r_st = self._run_cli("status", "--json")
        self.assertEqual(r_st.returncode, 0, r_st.stderr)
        self.assertEqual(json.loads(r_st.stdout)["state"], "not_installed")

        for sub in ("search", "vsearch", "query"):
            r = self._run_cli(sub, "测试")
            self.assertEqual(r.returncode, 2)
            self.assertIn("[qmd:error:not_installed]", r.stderr)

    def test_setup_prereq_node_below_22_rejected(self):
        self._install_stubs(node_version="20.11.0", node_abi="115")
        res = self._run_cli("setup")
        self.assertEqual(res.returncode, 3)
        self.assertIn("[qmd:error:prereq]", res.stderr)

    def test_setup_isolated_install_and_never_pulls_when_gguf_cached(self):
        paths = qmd_env.qmd_paths(self.root)
        res = self._run_cli("setup")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(paths.config_yml.is_file())
        self.assertTrue(paths.runtime_json.is_file())
        self.assertFalse((self.fake_home / ".config" / "qmd").exists())
        self.assertFalse((self.fake_home / ".cache" / "qmd").exists())

        calls = self._calls()
        self.assertEqual(calls[0]["tool"], "npm")
        self.assertIn("--save-exact", calls[0]["argv"])
        self.assertNotIn("--ignore-scripts", calls[0]["argv"])
        self.assertIn(qmd_env.QMD_PACKAGE_SPEC, calls[0]["argv"])
        self.assertEqual(calls[0]["env"]["npm_config_cache"], str(paths.npm_cache_dir))

        qmd_cmds = [c["argv"][3] for c in calls[1:]]
        self.assertEqual(qmd_cmds, ["update", "pull", "embed", "status"])
        for c in calls[1:]:
            self.assertEqual(c["argv"][1:3], ["--index", "index"])
            self.assertEqual(c["env"]["QMD_CONFIG_DIR"], str(paths.config_dir))
            self.assertEqual(c["env"]["XDG_CACHE_HOME"], str(paths.cache_dir))
            self.assertIsNone(c["env"]["INDEX_PATH"])
            self.assertIsNone(c["env"]["XDG_CONFIG_HOME"])

        # Re-run setup when only 1 .gguf exists -> MUST NOT call pull, AND warns about missing models
        self.log_file.unlink()
        paths.models_dir.mkdir(parents=True, exist_ok=True)
        (paths.models_dir / "hf_Qwen_Qwen3-Embedding-0.6B-Q8_0.gguf").write_bytes(b"GGUF")
        res2 = self._run_cli("setup")
        self.assertEqual(res2.returncode, 0, res2.stderr)
        qmd_cmds2 = [c["argv"][3] for c in self._calls()[1:]]
        self.assertNotIn("pull", qmd_cmds2)
        self.assertEqual(qmd_cmds2, ["update", "embed", "status"])
        self.assertIn("[qmd:warn:model_missing]", res2.stderr)
        self.assertIn("qmd-query-expansion-1.7B-q4_k_m.gguf", res2.stderr)
        self.assertIn("qwen3-reranker-0.6b-q8_0.gguf", res2.stderr)
        self.assertIn("--allow-download", res2.stderr)

    def test_sync_heals_stale_config_never_pulls_and_maps_embed_lock_busy(self):
        paths = self._seed_ready_install()
        paths.config_yml.write_text("collections: {}\n", encoding="utf-8")

        res = self._run_cli("sync", "--force", "--timeout", "7")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(paths.config_yml.read_text(encoding="utf-8"), qmd_env.render_index_yml(self.root))
        cmds = [c["argv"][3:] for c in self._calls()]
        self.assertEqual(cmds, [["update"], ["embed", "--timeout", "7", "--force"]])

        # Simulate concurrent embed lock busy on stdout (matching real qmd) -> exit code 4
        self.log_file.unlink()
        busy_code = (
            'if "embed" in sys.argv:\n'
            f'    sys.stdout.write({qmd_env.EMBED_LOCK_BUSY_MESSAGE!r} + "\\n")\n'
            '    sys.exit(0)\n'
        )
        self._install_stubs(node_version="24.2.0", node_abi="137", extra_behavior=busy_code)
        res_busy = self._run_cli("sync")
        self.assertEqual(res_busy.returncode, 4)
        self.assertIn("[qmd:warn:embed_busy]", res_busy.stderr)

    def test_search_collection_isolation_expansion_and_passthrough(self):
        self._seed_ready_install()

        # Default forces -c wiki
        r1 = self._run_cli("vsearch", "-n", "5", "--json", "--no-gpu", "中文", "检索")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        c1 = self._calls()[-1]
        self.assertEqual(c1["argv"][1:6], ["--index", "index", "vsearch", "-c", "wiki"])
        self.assertIn("--no-gpu", c1["argv"])
        self.assertEqual(c1["env"]["QMD_FORCE_CPU"], "1")
        self.assertEqual(c1["argv"][-1], "中文 检索")

        # -c all expands to -c wiki -c raw
        r2 = self._run_cli("query", "-c", "all", "--no-rerank", "-C", "15", "--explain", "对比")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        c2 = self._calls()[-1]
        self.assertEqual(c2["argv"][3:8], ["query", "-c", "wiki", "-c", "raw"])
        self.assertIn("--no-rerank", c2["argv"])
        self.assertIn("--candidate-limit", c2["argv"])
        self.assertIn("--explain", c2["argv"])

        # Invalid collection rejected with exit 2
        r_bad = self._run_cli("search", "-c", "unknown", "test")
        self.assertEqual(r_bad.returncode, 2)
        self.assertIn("[qmd:error:invalid_collection]", r_bad.stderr)

    def test_model_missing_gate_and_needs_embed_behavior(self):
        # Missing generate/rerank models blocks vsearch & query unless --allow-download
        self._seed_ready_install(models=["hf_Qwen_Qwen3-Embedding-0.6B-Q8_0.gguf"])
        r_vs_miss = self._run_cli("vsearch", "问题")
        self.assertEqual(r_vs_miss.returncode, 2)
        self.assertIn("[qmd:error:model_missing]", r_vs_miss.stderr)
        self.assertIn("--allow-download", r_vs_miss.stderr)
        self.assertNotIn("wiki_qmd.py setup", r_vs_miss.stderr)
        r_q = self._run_cli("query", "问题")
        self.assertEqual(r_q.returncode, 2)
        self.assertIn("[qmd:error:model_missing]", r_q.stderr)
        self.assertIn("--allow-download", r_q.stderr)
        self.assertNotIn("wiki_qmd.py setup", r_q.stderr)

        r_allow = self._run_cli("query", "--allow-download", "问题")
        self.assertEqual(r_allow.returncode, 0, r_allow.stderr)

        vsearch_models = [
            "hf_Qwen_Qwen3-Embedding-0.6B-Q8_0.gguf",
            "hf_tobil_qmd-query-expansion-1.7B-q4_k_m.gguf",
        ]
        concept_dir = TYPE_TO_DIR["concept"]
        # 0 vectors -> search warns and runs; vsearch exits 2
        self._seed_ready_install(
            docs=[("wiki", f"{concept_dir}/a.md", "h1", 1)],
            vectors=[],
            models=vsearch_models,
        )
        r_bm25 = self._run_cli("search", "词")
        self.assertEqual(r_bm25.returncode, 0, r_bm25.stderr)
        self.assertIn("[qmd:warn:needs_embed]", r_bm25.stderr)

        r_vs0 = self._run_cli("vsearch", "语义")
        self.assertEqual(r_vs0.returncode, 2)
        self.assertIn("[qmd:error:needs_embed]", r_vs0.stderr)

        # Existing vectors + pending new doc -> vsearch warns and proceeds
        self._seed_ready_install(
            docs=[("wiki", f"{concept_dir}/a.md", "h1", 1), ("wiki", f"{concept_dir}/b.md", "h2", 1)],
            vectors=[("h1", 0, qmd_env.EMBED_MODEL_URI, 1)],
            models=vsearch_models,
        )
        r_vs_pend = self._run_cli("vsearch", "语义")
        self.assertEqual(r_vs_pend.returncode, 0, r_vs_pend.stderr)
        self.assertIn("[qmd:warn:needs_embed]", r_vs_pend.stderr)

    def test_abi_mismatch_stale_config_and_sync_failure_codes(self):
        paths = self._seed_ready_install()
        # STALE_CONFIG blocks search with exit 2
        paths.config_yml.write_text("collections: {}\n", encoding="utf-8")
        r_stale = self._run_cli("search", "测试")
        self.assertEqual(r_stale.returncode, 2)
        self.assertIn("[qmd:error:stale_config]", r_stale.stderr)

        # ABI mismatch blocks sync and vsearch with exit 2
        qmd_env.write_index_yml(paths)
        self._install_stubs(node_version="25.0.0", node_abi="141")
        r_abi_sync = self._run_cli("sync")
        self.assertEqual(r_abi_sync.returncode, 2)
        self.assertIn("[qmd:error:abi_mismatch]", r_abi_sync.stderr)
        r_abi_vs = self._run_cli("vsearch", "测试")
        self.assertEqual(r_abi_vs.returncode, 2)
        self.assertIn("[qmd:error:abi_mismatch]", r_abi_vs.stderr)

        # Restore ABI, test sync --no-embed and sync update failure -> exit 1
        self._install_stubs(node_version="24.2.0", node_abi="137")
        r_no_emb = self._run_cli("sync", "--no-embed")
        self.assertEqual(r_no_emb.returncode, 0, r_no_emb.stderr)
        self.assertEqual([c["argv"][3] for c in self._calls()], ["update"])

        self._install_stubs(
            node_version="24.2.0",
            node_abi="137",
            extra_behavior='if "update" in sys.argv: sys.exit(1)\n',
        )
        # Simulate pre-migration stale snapshot in runtime.json; failed sync update must NOT mark READY
        rt_data = qmd_env.read_runtime(paths)
        assert rt_data is not None
        rt_data["snapshot"]["wiki_path"] = str((self.root / "wiki").resolve())
        qmd_env.write_text_atomic(paths.runtime_json, json.dumps(rt_data) + "\n")
        r_fail = self._run_cli("sync")
        self.assertEqual(r_fail.returncode, 1)
        self.assertIn("[qmd:error:sync]", r_fail.stderr)
        r_post_fail = self._run_cli("search", "测试")
        self.assertEqual(r_post_fail.returncode, 2)
        self.assertIn("[qmd:error:stale_config]", r_post_fail.stderr)

    def test_setup_abi_change_rebuilds_and_defers_runtime_write_until_status_ok(self):
        # Seed prior install with ABI 137
        paths = self._seed_ready_install()
        self.assertEqual(qmd_env.read_runtime(paths)["node_abi"], "137")

        # Upgrade node to ABI 141, but make `qmd status` fail (simulating broken native addon)
        self._install_stubs(
            node_version="25.9.0",
            node_abi="141",
            extra_behavior='if "status" in sys.argv: sys.exit(1)\n',
        )
        res = self._run_cli("setup", "--skip-pull", "--skip-embed")
        self.assertEqual(res.returncode, 1)
        self.assertIn("[qmd:error:setup]", res.stderr)

        # Verify npm rebuild was invoked on ABI change
        npm_subcmds = [c["argv"][0] for c in self._calls() if c["tool"] == "npm"]
        self.assertEqual(npm_subcmds, ["install", "rebuild"])

        # runtime.json must NOT be overwritten with ABI 141 when setup failed
        self.assertEqual(qmd_env.read_runtime(paths)["node_abi"], "137")
        st = qmd_env.inspect_state(
            self.root, probe_node_fn=lambda _: ("25.9.0", 25, "141")
        )
        self.assertEqual(st.state, qmd_env.InstallState.INCOMPLETE)
        self.assertEqual(st.reason, "abi_mismatch")

    def test_setup_npm_failure_and_skip_flags(self):
        paths = qmd_env.qmd_paths(self.root)
        # npm install fails -> exit 1, no runtime.json created
        self._install_stubs(
            node_version="24.2.0",
            node_abi="137",
            npm_extra_behavior="sys.exit(1)\n",
        )
        res_fail = self._run_cli("setup")
        self.assertEqual(res_fail.returncode, 1)
        self.assertIn("[qmd:error:npm_install]", res_fail.stderr)
        self.assertFalse(paths.runtime_json.exists())

        # --skip-pull --skip-embed skips pull & embed and writes runtime.json after status passes
        self.log_file.unlink()
        self._install_stubs(node_version="24.2.0", node_abi="137")
        res_skip = self._run_cli("setup", "--skip-pull", "--skip-embed")
        self.assertEqual(res_skip.returncode, 0, res_skip.stderr)
        qmd_cmds = [c["argv"][3] for c in self._calls() if c["tool"] == "node_qmd"]
        self.assertEqual(qmd_cmds, ["update", "status"])
        self.assertEqual(qmd_env.read_runtime(paths)["node_abi"], "137")

    def test_embed_utf8_symbols_and_cp936_stdout_and_root_aware_hints(self):
        import wiki_qmd

        # 1. Embed stream containing UTF-8 checkmarks + lock busy -> exit 4 without UnicodeDecodeError
        paths = self._seed_ready_install()
        self._install_stubs(
            node_version="24.2.0",
            node_abi="137",
            extra_behavior=(
                'if "embed" in sys.argv:\n'
                '    sys.stdout.buffer.write("✓ Done! ⚠ Another embed process is already running. Skipping.\\n".encode("utf-8"))\n'
                '    sys.stdout.flush()\n'
                '    sys.exit(0)\n'
            ),
        )
        r_busy = self._run_cli("sync", extra_env={"PYTHONIOENCODING": "cp936"})
        self.assertEqual(r_busy.returncode, 4, r_busy.stderr)
        self.assertIn("✓ Done!", r_busy.stdout)

        # 2. Legacy cp936 stdout with emoji in --root path does not crash status --json
        emoji_root = Path(self.tmp.name) / "中文📚"
        emoji_root.mkdir()
        r_json = subprocess.run(
            [sys.executable, str(CLI_SCRIPT), "--root", str(emoji_root), "status", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "cp936"},
        )
        self.assertEqual(r_json.returncode, 0, r_json.stderr)
        parsed = json.loads(r_json.stdout)
        self.assertEqual(parsed["state"], "not_installed")

        # 3. Platform- and --root-aware reinstall hints never point at wrong CWD
        win_hint = wiki_qmd._reinstall_hint(paths, self.root, platform="win32")
        self.assertIn("Remove-Item -LiteralPath", win_hint)
        self.assertIn(str(paths.qmd_dir / "node_modules"), win_hint)
        self.assertIn("python scripts/wiki_qmd.py --root", win_hint)

        posix_hint = wiki_qmd._reinstall_hint(paths, self.root, platform="darwin")
        self.assertIn("rm -rf", posix_hint)
        self.assertIn(str(paths.qmd_dir / "node_modules"), posix_hint)
        self.assertIn("python3 scripts/wiki_qmd.py --root", posix_hint)

        # 4. Even without explicit --root from another CWD, reinstall hint targets absolute paths.qmd_dir
        orig_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as other_cwd:
            try:
                os.chdir(other_cwd)
                no_root_posix = wiki_qmd._reinstall_hint(paths, None, platform="darwin")
                no_root_win = wiki_qmd._reinstall_hint(paths, None, platform="win32")
            finally:
                os.chdir(orig_cwd)
        self.assertIn(str(paths.qmd_dir / "node_modules"), no_root_posix)
        self.assertIn(str(paths.root), no_root_posix)
        self.assertIn(str(paths.qmd_dir / "node_modules"), no_root_win)
        self.assertIn(str(paths.root), no_root_win)

    def test_bm25_recovery_hints_keep_no_embed(self):
        concept_dir = TYPE_TO_DIR["concept"]
        # 1. update fails during `sync --no-embed` -> recovery command keeps `--no-embed`
        self._seed_ready_install(
            docs=[("wiki", f"{concept_dir}/a.md", "h1", 1)],
            vectors=[],
        )
        self._install_stubs(
            node_version="24.2.0",
            node_abi="137",
            extra_behavior='if "update" in sys.argv: sys.exit(1)\n',
        )
        r_sync = self._run_cli("sync", "--no-embed")
        self.assertEqual(r_sync.returncode, 1)
        self.assertIn("sync --no-embed", r_sync.stderr)

        # 2. needs_embed/no_vectors: `search` warns with both `sync` and `sync --no-embed`;
        #    `status` hint line includes `--no-embed`.
        self._install_stubs(node_version="24.2.0", node_abi="137")
        r_search = self._run_cli("search", "词")
        self.assertEqual(r_search.returncode, 0, r_search.stderr)
        self.assertIn("sync", r_search.stderr)
        self.assertIn("sync --no-embed", r_search.stderr)

        r_status = self._run_cli("status")
        self.assertEqual(r_status.returncode, 0, r_status.stderr)
        hint_lines = [ln for ln in r_status.stdout.splitlines() if ln.startswith("hint:")]
        self.assertEqual(len(hint_lines), 1)
        self.assertIn("--no-embed", hint_lines[0])


if __name__ == "__main__":
    unittest.main()
