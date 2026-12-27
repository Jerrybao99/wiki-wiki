#!/usr/bin/env python3
"""Pure-stdlib config, environment isolation, and state probe for local QMD."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from wiki_common import RAW_DIR, TYPE_TO_DIR, WIKI_DIR, find_repo_root  # noqa: E402

QMD_PACKAGE_SPEC = "@tobilu/qmd@2.9.0"
MIN_NODE_MAJOR = 22
INDEX_NAME = "index"
RAW_PATTERN = "{*.[mM][dD],[0-9][0-9][0-9][0-9]/*.[mM][dD],[0-9][0-9][0-9][0-9]/{0[1-9],1[0-2]}/*.[mM][dD]}"
ALLOWED_COLLECTIONS: tuple[str, ...] = ("wiki", "raw", "all")
EMBED_LOCK_BUSY_MESSAGE = "Another embed process is already running. Skipping."
EMBED_MODEL_URI = "hf:Qwen/Qwen3-Embedding-0.6B-GGUF/Qwen3-Embedding-0.6B-Q8_0.gguf"
GENERATE_MODEL_URI = "hf:tobil/qmd-query-expansion-1.7B-gguf/qmd-query-expansion-1.7B-q4_k_m.gguf"
RERANK_MODEL_URI = "hf:ggml-org/Qwen3-Reranker-0.6B-Q8_0-GGUF/qwen3-reranker-0.6b-q8_0.gguf"


class InstallState(str, Enum):
    NOT_INSTALLED = "not_installed"
    INCOMPLETE = "incomplete"
    STALE_CONFIG = "stale_config"
    NEEDS_EMBED = "needs_embed"
    READY = "ready"


@dataclass(frozen=True)
class QmdPaths:
    root: Path
    qmd_dir: Path
    pkg_json: Path
    runtime_json: Path
    npm_cache_dir: Path
    qmd_bin: Path
    config_dir: Path
    config_yml: Path
    cache_dir: Path
    sqlite_db: Path
    models_dir: Path


@dataclass(frozen=True)
class DbStats:
    exists: bool
    collections: dict[str, int]
    active_docs: int
    vector_count: int
    pending_embed: int
    error: str | None = None


@dataclass(frozen=True)
class InspectResult:
    state: InstallState
    reason: str
    detail: str
    paths: QmdPaths
    runtime: dict[str, Any] | None
    db: DbStats


def qmd_paths(root: Path | None = None) -> QmdPaths:
    resolved = find_repo_root(root)
    qmd = resolved / ".qmd"
    cfg = qmd / "config"
    cache = qmd / "cache"
    return QmdPaths(
        root=resolved,
        qmd_dir=qmd,
        pkg_json=qmd / "package.json",
        runtime_json=qmd / "runtime.json",
        npm_cache_dir=qmd / "npm-cache",
        qmd_bin=qmd / "node_modules" / "@tobilu" / "qmd" / "bin" / "qmd",
        config_dir=cfg,
        config_yml=cfg / f"{INDEX_NAME}.yml",
        cache_dir=cache,
        sqlite_db=cache / "qmd" / f"{INDEX_NAME}.sqlite",
        models_dir=cache / "qmd" / "models",
    )


def wiki_glob_pattern() -> str:
    """Derive wiki whitelist glob mask directly from wiki_common.TYPE_TO_DIR."""
    return "{" + ",".join(TYPE_TO_DIR.values()) + "}/**/*.md"


def expected_snapshot(root: Path) -> dict[str, str]:
    resolved = find_repo_root(root)
    return {
        "package": QMD_PACKAGE_SPEC,
        "root": str(resolved),
        "embed_model": EMBED_MODEL_URI,
        "wiki_path": str((resolved / WIKI_DIR).resolve()),
        "wiki_pattern": wiki_glob_pattern(),
        "raw_path": str((resolved / RAW_DIR).resolve()),
        "raw_pattern": RAW_PATTERN,
    }


def _yq(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def render_index_yml(root: Path) -> str:
    """Declaratively render .qmd/config/index.yml from SSOT constants."""
    snap = expected_snapshot(root)
    wiki_ctx = "LLM Wiki 结构化知识层（来源、实体、概念、比较与综述页面）"
    raw_ctx = "LLM Wiki 原始只读资料归档层（仅显式指定 -c raw 或 -c all 时检索）"
    return (
        f"global_context: {_yq('LLM Wiki 泛领域持久化个人知识库')}\n"
        f"models:\n"
        f"  embed: {_yq(snap['embed_model'])}\n"
        f"collections:\n"
        f"  wiki:\n"
        f"    path: {_yq(snap['wiki_path'])}\n"
        f"    pattern: {_yq(snap['wiki_pattern'])}\n"
        f"    context:\n"
        f'      "/": {_yq(wiki_ctx)}\n'
        f"  raw:\n"
        f"    path: {_yq(snap['raw_path'])}\n"
        f"    pattern: {_yq(snap['raw_pattern'])}\n"
        f"    includeByDefault: false\n"
        f"    context:\n"
        f'      "/": {_yq(raw_ctx)}\n'
    )


def index_yml_matches(cfg_text: str, snap: dict[str, str]) -> bool:
    """Semantically verify SSOT fields in index.yml (tolerates QMD reformatting)."""
    sec = ""
    col = ""
    found: dict[tuple[str, str, str], str] = {}
    for raw in cfg_text.splitlines():
        line = raw.rstrip()
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        indent = len(line) - len(stripped)
        key, _, val = stripped.partition(":")
        k = key.strip()
        v = val.strip()
        if len(v) >= 2 and v[0] == v[-1] == '"':
            try:
                v = str(json.loads(v))
            except json.JSONDecodeError:
                return False
        elif len(v) >= 2 and v[0] == v[-1] == "'":
            v = v[1:-1].replace("''", "'")
        if indent == 0:
            sec, col = k, ""
        elif indent == 2 and sec == "models":
            found[("models", "", k)] = v
        elif indent == 2 and sec == "collections":
            col = k
        elif indent == 4 and sec == "collections" and col:
            found[("collections", col, k)] = v
    return (
        found.get(("models", "", "embed")) == snap["embed_model"]
        and found.get(("collections", "wiki", "path")) == snap["wiki_path"]
        and found.get(("collections", "wiki", "pattern")) == snap["wiki_pattern"]
        and found.get(("collections", "raw", "path")) == snap["raw_path"]
        and found.get(("collections", "raw", "pattern")) == snap["raw_pattern"]
        and found.get(("collections", "raw", "includeByDefault"), "").lower() == "false"
    )


def write_text_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def write_index_yml(paths: QmdPaths) -> Path:
    write_text_atomic(paths.config_yml, render_index_yml(paths.root))
    return paths.config_yml


def read_runtime(paths: QmdPaths) -> dict[str, Any] | None:
    try:
        data = json.loads(paths.runtime_json.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def write_runtime(
    paths: QmdPaths, node_path: str, node_version: str, node_abi: str
) -> Path:
    payload = {
        "node_path": node_path,
        "node_version": node_version,
        "node_abi": str(node_abi),
        "snapshot": expected_snapshot(paths.root),
    }
    write_text_atomic(
        paths.runtime_json, json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    )
    return paths.runtime_json


def probe_node(node_bin: str) -> tuple[str | None, int | None, str | None]:
    """Return (version, major, modules_abi) for a Node executable."""
    script = "JSON.stringify({v:process.versions.node,m:process.versions.modules})"
    try:
        res = subprocess.run(
            [node_bin, "-p", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        if res.returncode != 0:
            return None, None, None
        info = json.loads(res.stdout.strip().splitlines()[-1])
        ver = str(info["v"])
        return ver, int(ver.split(".", 1)[0]), str(info["m"])
    except (
        OSError,
        subprocess.SubprocessError,
        IndexError,
        KeyError,
        TypeError,
        ValueError,
        json.JSONDecodeError,
    ):
        return None, None, None


def build_qmd_env(
    paths: QmdPaths,
    base_env: Mapping[str, str] | None = None,
    *,
    force_cpu: bool = False,
) -> dict[str, str]:
    """Construct a strictly project-isolated environment for npm and qmd."""
    env = dict(os.environ if base_env is None else base_env)
    env.pop("INDEX_PATH", None)
    env.pop("XDG_CONFIG_HOME", None)
    env["QMD_CONFIG_DIR"] = str(paths.config_dir)
    env["XDG_CACHE_HOME"] = str(paths.cache_dir)
    env["npm_config_cache"] = str(paths.npm_cache_dir)
    if force_cpu:
        env["QMD_FORCE_CPU"] = "1"
    return env


def has_any_gguf(models_dir: Path) -> bool:
    return models_dir.is_dir() and any(
        p.is_file() and p.name.lower().endswith(".gguf") for p in models_dir.iterdir()
    )


def required_model_uris(command: str, *, no_rerank: bool = False) -> tuple[str, ...]:
    if command == "vsearch":
        return (EMBED_MODEL_URI, GENERATE_MODEL_URI)
    if command == "query":
        if no_rerank:
            return (EMBED_MODEL_URI, GENERATE_MODEL_URI)
        return (EMBED_MODEL_URI, GENERATE_MODEL_URI, RERANK_MODEL_URI)
    return ()


def missing_models(models_dir: Path, uris: Iterable[str]) -> list[str]:
    cached = (
        [
            p.name.lower()
            for p in models_dir.iterdir()
            if p.is_file() and p.name.lower().endswith(".gguf")
        ]
        if models_dir.is_dir()
        else []
    )
    names = [u.rsplit("/", 1)[-1] for u in uris]
    return [f for f in names if not any(f.lower() in name for name in cached)]


def inspect_db(paths: QmdPaths, embed_model: str = EMBED_MODEL_URI) -> DbStats:
    if not paths.sqlite_db.is_file():
        return DbStats(False, {}, 0, 0, 0)
    conn: sqlite3.Connection | None = None
    try:
        db_uri = f"{paths.sqlite_db.resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(db_uri, uri=True, timeout=1.0)
        tables = {
            r[0]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        if "documents" not in tables:
            return DbStats(True, {}, 0, 0, 0)
        cols = dict(
            conn.execute(
                "SELECT collection, COUNT(*) FROM documents "
                "WHERE active = 1 GROUP BY collection"
            )
        )
        active = sum(cols.values())
        if "content_vectors" not in tables:
            pend_row = conn.execute(
                "SELECT COUNT(DISTINCT hash) FROM documents WHERE active = 1"
            ).fetchone()
            return DbStats(True, cols, active, 0, int(pend_row[0]))
        vecs = int(
            conn.execute(
                "SELECT COUNT(*) FROM content_vectors WHERE model = ?",
                (embed_model,),
            ).fetchone()[0]
        )
        cv_cols = {r[1] for r in conn.execute("PRAGMA table_info(content_vectors)")}
        if "total_chunks" in cv_cols:
            sql = (
                "SELECT COUNT(DISTINCT d.hash) FROM documents d LEFT JOIN ("
                "SELECT hash, COUNT(*) AS cc, MAX(total_chunks) AS tc "
                "FROM content_vectors WHERE model = ? GROUP BY hash) v "
                "ON d.hash = v.hash WHERE d.active = 1 "
                "AND (v.hash IS NULL OR v.cc < v.tc)"
            )
        else:
            sql = (
                "SELECT COUNT(DISTINCT d.hash) FROM documents d LEFT JOIN ("
                "SELECT DISTINCT hash FROM content_vectors WHERE model = ?) v "
                "ON d.hash = v.hash WHERE d.active = 1 AND v.hash IS NULL"
            )
        pending = int(conn.execute(sql, (embed_model,)).fetchone()[0])
        return DbStats(True, cols, active, vecs, pending)
    except sqlite3.Error as exc:
        return DbStats(True, {}, 0, 0, 0, error=str(exc))
    finally:
        if conn is not None:
            conn.close()


def inspect_state(
    root: Path | None = None,
    *,
    probe_node_fn: Callable[[str], tuple[str | None, int | None, str | None]] = probe_node,
) -> InspectResult:
    """Evaluate the five-state InstallState machine for root/.qmd."""
    paths = qmd_paths(root)
    empty = DbStats(False, {}, 0, 0, 0)

    def make(
        state: InstallState,
        reason: str,
        detail: str,
        rt: dict[str, Any] | None = None,
        db: DbStats = empty,
    ) -> InspectResult:
        return InspectResult(state, reason, detail, paths, rt, db)

    if not paths.qmd_bin.is_file():
        return make(InstallState.NOT_INSTALLED, "missing_bin", "未安装 .qmd/ 依赖")
    try:
        cfg_text = paths.config_yml.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return make(
            InstallState.INCOMPLETE,
            "missing_config",
            "缺少或无法读取 .qmd/config/index.yml",
        )
    rt = read_runtime(paths)
    if not rt or not rt.get("node_path") or not rt.get("node_abi"):
        return make(
            InstallState.INCOMPLETE, "missing_runtime", "缺少或损坏 .qmd/runtime.json", rt
        )
    node_path = str(rt["node_path"])
    if not Path(node_path).is_file():
        return make(
            InstallState.INCOMPLETE,
            "missing_node",
            f"安装期 Node 不存在: {node_path}",
            rt,
        )
    _, _, cur_abi = probe_node_fn(node_path)
    if cur_abi is None or str(cur_abi) != str(rt["node_abi"]):
        return make(
            InstallState.INCOMPLETE,
            "abi_mismatch",
            f"Node ABI 失配: 记录={rt['node_abi']}, 当前={cur_abi}",
            rt,
        )
    snap = expected_snapshot(paths.root)
    if rt.get("snapshot") != snap or not index_yml_matches(cfg_text, snap):
        return make(
            InstallState.STALE_CONFIG,
            "stale_config",
            "配置与当前仓库路径或 SSOT 掩码不一致",
            rt,
        )
    db = inspect_db(paths)
    if not db.exists:
        return make(InstallState.NEEDS_EMBED, "missing_db", "SQLite 索引尚未创建", rt, db)
    if db.error:
        return make(
            InstallState.NEEDS_EMBED, "db_error", f"SQLite 读取失败: {db.error}", rt, db
        )
    if db.vector_count == 0:
        return make(
            InstallState.NEEDS_EMBED, "no_vectors", "尚无当前模型的向量记录", rt, db
        )
    if db.pending_embed > 0:
        return make(
            InstallState.NEEDS_EMBED,
            "pending_embed",
            f"有 {db.pending_embed} 篇活跃文档待嵌入",
            rt,
            db,
        )
    return make(InstallState.READY, "ok", "就绪", rt, db)
