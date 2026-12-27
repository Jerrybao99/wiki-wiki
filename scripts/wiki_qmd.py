#!/usr/bin/env python3
"""Cross-tool Python CLI wrapper for project-isolated QMD semantic search.

Subcommands: setup | sync | search | vsearch | query | status
Pure Python 3.10+ standard library; strictly isolated inside <repo>/.qmd/.
"""

from __future__ import annotations

import argparse
import json
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from qmd_env import (  # noqa: E402
    ALLOWED_COLLECTIONS,
    EMBED_LOCK_BUSY_MESSAGE,
    EMBED_MODEL_URI,
    INDEX_NAME,
    MIN_NODE_MAJOR,
    QMD_PACKAGE_SPEC,
    InstallState,
    QmdPaths,
    build_qmd_env,
    has_any_gguf,
    inspect_state,
    missing_models,
    probe_node,
    qmd_paths,
    read_runtime,
    required_model_uris,
    write_index_yml,
    write_runtime,
    write_text_atomic,
)

from wiki_common import configure_stdio, python_cmd  # noqa: E402


def _quote_arg(value: str, platform: str) -> str:
    if platform == "win32":
        escaped = value.replace("'", "''")
        return f"'{escaped}'"
    return shlex.quote(value)


def _qmd_cmd(
    subcmd: str,
    root_arg: Path | None = None,
    platform: str | None = None,
    *,
    paths: QmdPaths | None = None,
) -> str:
    plat = sys.platform if platform is None else platform
    script_ref = "scripts/wiki_qmd.py"
    effective_root = root_arg
    if effective_root is None and paths is not None:
        try:
            if Path.cwd().resolve() != paths.root:
                script_ref = _quote_arg(str(Path(__file__).resolve()), plat)
                effective_root = paths.root
        except OSError:
            pass
    base = f"{python_cmd(plat)} {script_ref}"
    if effective_root is not None:
        base += f" --root {_quote_arg(str(effective_root), plat)}"
    return f"{base} {subcmd}"


def _reinstall_hint(
    paths: QmdPaths, root_arg: Path | None = None, platform: str | None = None
) -> str:
    plat = sys.platform if platform is None else platform
    setup_cmd = _qmd_cmd("setup", root_arg, plat, paths=paths)
    target = str(paths.qmd_dir / "node_modules")
    if plat == "win32":
        return (
            f"PowerShell 先执行 Remove-Item -LiteralPath {_quote_arg(target, plat)} "
            f"-Recurse -Force，再执行 {setup_cmd}"
        )
    return f"先执行 rm -rf {_quote_arg(target, plat)}，再执行 {setup_cmd}"


def _find_npm(platform: str | None = None) -> str | None:
    plat = sys.platform if platform is None else platform
    if plat == "win32":
        return shutil.which("npm.cmd") or shutil.which("npm")
    return shutil.which("npm")


def _eprint(msg: str) -> None:
    print(msg, file=sys.stderr)


def _fmt_timeout(minutes: float) -> str:
    return str(int(minutes)) if float(minutes).is_integer() else str(minutes)


def _run_qmd(
    paths: QmdPaths,
    node_path: str,
    qmd_args: list[str],
    *,
    force_cpu: bool = False,
) -> subprocess.CompletedProcess[str]:
    cmd = [node_path, str(paths.qmd_bin), "--index", INDEX_NAME, *qmd_args]
    return subprocess.run(
        cmd,
        cwd=str(paths.root),
        env=build_qmd_env(paths, force_cpu=force_cpu),
        text=True,
    )


def _run_embed(
    paths: QmdPaths,
    node_path: str,
    timeout: float,
    *,
    force: bool = False,
    stage_tag: str,
    t0: float,
    recovery: str = "",
    root_arg: Path | None = None,
) -> int:
    embed_args = ["embed", "--timeout", _fmt_timeout(timeout)]
    if force:
        embed_args.append("--force")
    cmd = [node_path, str(paths.qmd_bin), "--index", INDEX_NAME, *embed_args]
    busy = False
    proc = subprocess.Popen(
        cmd,
        cwd=str(paths.root),
        env=build_qmd_env(paths),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    assert proc.stdout is not None
    for line in proc.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
        if EMBED_LOCK_BUSY_MESSAGE in line:
            busy = True
    rc = proc.wait()
    if busy:
        _eprint(
            f"[qmd:warn:embed_busy] 检测到并发 embed 锁冲突，请稍后重试: "
            f"{_qmd_cmd('sync', root_arg, paths=paths)}"
        )
        return 4
    if rc != 0:
        tail = f"，恢复命令: {recovery}" if recovery else ""
        elapsed = time.monotonic() - t0
        _eprint(f"[qmd:error:{stage_tag}] stage=embed 失败（耗时 {elapsed:.2f}s）{tail}")
        return 1
    return 0


def _incomplete_error(
    paths: QmdPaths, reason: str, detail: str, root_arg: Path | None = None
) -> int:
    prefix = "[qmd:error:abi_mismatch]" if reason == "abi_mismatch" else "[qmd:error:incomplete]"
    _eprint(f"{prefix} {detail}。{_reinstall_hint(paths, root_arg)}")
    return 2


def _cmd_setup(args: argparse.Namespace) -> int:
    t0 = time.monotonic()
    if args.timeout < 0:
        _eprint("[qmd:error:invalid_args] --timeout 必须为非负分钟数")
        return 2
    node_path = shutil.which("node")
    npm_path = _find_npm()
    if not node_path or not npm_path:
        _eprint(f"[qmd:error:prereq] 未找到 node 或 npm（需要 Node.js >= {MIN_NODE_MAJOR}.0.0）")
        return 3
    node_ver, node_major, node_abi = probe_node(node_path)
    if node_major is None or node_abi is None or node_major < MIN_NODE_MAJOR:
        _eprint(
            f"[qmd:error:prereq] 检测到 Node {node_ver or 'unknown'}，"
            f"需要 >= {MIN_NODE_MAJOR}.0.0"
        )
        return 3

    paths = qmd_paths(args.root)
    prev_rt = read_runtime(paths)
    paths.qmd_dir.mkdir(parents=True, exist_ok=True)
    paths.npm_cache_dir.mkdir(parents=True, exist_ok=True)
    if not paths.pkg_json.is_file():
        pkg_text = json.dumps({"name": "llm-wiki-qmd-local", "private": True}, indent=2) + "\n"
        write_text_atomic(paths.pkg_json, pkg_text)

    iso_env = build_qmd_env(paths)
    try:
        npm_res = subprocess.run(
            [
                npm_path,
                "install",
                "--prefix",
                ".qmd",
                "--save-exact",
                "--no-audit",
                "--no-fund",
                QMD_PACKAGE_SPEC,
            ],
            cwd=str(paths.root),
            env=iso_env,
            text=True,
        )
    except OSError as exc:
        _eprint(
            f"[qmd:error:npm_install] 无法启动 npm（{npm_path}）: {exc}（耗时 {time.monotonic() - t0:.2f}s）。"
        )
        return 1
    if npm_res.returncode != 0 or not paths.qmd_bin.is_file():
        _eprint(
            f"[qmd:error:npm_install] 安装 {QMD_PACKAGE_SPEC} 失败（耗时 {time.monotonic() - t0:.2f}s）。"
            "若遇到原生模块编译失败：macOS 请先安装 Xcode CLT（xcode-select --install），"
            "Windows（仅支持 x64）建议优先改用 Node 22/24 LTS 预编译包或安装 Visual Studio C++ 构建工具后重跑 setup。"
        )
        return 1

    if prev_rt and str(prev_rt.get("node_abi", "")) not in ("", str(node_abi)):
        try:
            reb = subprocess.run(
                [npm_path, "rebuild", "--prefix", ".qmd"],
                cwd=str(paths.root),
                env=iso_env,
                text=True,
            )
        except OSError as exc:
            _eprint(
                f"[qmd:error:npm_install] 无法启动 npm rebuild（{npm_path}）: {exc}（耗时 {time.monotonic() - t0:.2f}s）。"
                f"{_reinstall_hint(paths, args.root)}"
            )
            return 1
        if reb.returncode != 0:
            _eprint(
                f"[qmd:error:npm_install] 检测到 Node ABI 变更（{prev_rt.get('node_abi')} -> {node_abi}），"
                f"npm rebuild 失败（耗时 {time.monotonic() - t0:.2f}s）。{_reinstall_hint(paths, args.root)}"
            )
            return 1

    write_index_yml(paths)

    if _run_qmd(paths, node_path, ["update"]).returncode != 0:
        _eprint(f"[qmd:error:setup] stage=update 失败（耗时 {time.monotonic() - t0:.2f}s）")
        return 1

    if not args.skip_pull:
        if has_any_gguf(paths.models_dir):
            print("[qmd:info] 检测到已有 .gguf 模型缓存，跳过 pull（防离线清空缓存）")
            still_missing = missing_models(paths.models_dir, required_model_uris("query"))
            if still_missing:
                _eprint(
                    f"[qmd:warn:model_missing] 跳过 pull 后仍缺少模型: {', '.join(still_missing)}；"
                    "如需补齐请使用 vsearch/query 并显式传入 --allow-download（通过 resolveModelFile 安全下载，不删已有缓存）"
                )
        elif _run_qmd(paths, node_path, ["pull"]).returncode != 0:
            _eprint(f"[qmd:error:setup] stage=pull 失败（耗时 {time.monotonic() - t0:.2f}s）")
            return 1

    if not args.skip_embed:
        rc = _run_embed(
            paths, node_path, args.timeout, stage_tag="setup", t0=t0, root_arg=args.root
        )
        if rc != 0:
            return rc

    if _run_qmd(paths, node_path, ["status"]).returncode != 0:
        _eprint(f"[qmd:error:setup] stage=status 冒烟校验失败（耗时 {time.monotonic() - t0:.2f}s）")
        return 1

    write_runtime(paths, node_path, node_ver or "", node_abi)
    print(f"[qmd:ok] setup 完成 ({QMD_PACKAGE_SPEC}, elapsed={time.monotonic() - t0:.2f}s)")
    return 0


def _cmd_sync(args: argparse.Namespace) -> int:
    t0 = time.monotonic()
    if args.timeout < 0:
        _eprint("[qmd:error:invalid_args] --timeout 必须为非负分钟数")
        return 2
    info = inspect_state(args.root)
    if info.state == InstallState.NOT_INSTALLED:
        print("[qmd:skip] 本地 .qmd/ 未安装，跳过语义索引同步")
        return 0
    if info.state == InstallState.INCOMPLETE:
        return _incomplete_error(info.paths, info.reason, info.detail, args.root)

    assert info.runtime is not None
    node_path = str(info.runtime["node_path"])
    sync_cmd = _qmd_cmd("sync --no-embed" if args.no_embed else "sync", args.root, paths=info.paths)
    write_index_yml(info.paths)

    if _run_qmd(info.paths, node_path, ["update"]).returncode != 0:
        _eprint(
            f"[qmd:error:sync] stage=update 失败（耗时 {time.monotonic() - t0:.2f}s），"
            f"恢复命令: {sync_cmd}"
        )
        return 1

    write_runtime(
        info.paths,
        node_path,
        str(info.runtime.get("node_version", "")),
        str(info.runtime["node_abi"]),
    )

    if not args.no_embed:
        rc = _run_embed(
            info.paths,
            node_path,
            args.timeout,
            force=bool(args.force),
            stage_tag="sync",
            t0=t0,
            recovery=sync_cmd,
            root_arg=args.root,
        )
        if rc != 0:
            return rc

    print(f"[qmd:ok] sync 完成 (elapsed={time.monotonic() - t0:.2f}s)")
    return 0


def _cmd_search_family(cmd: str, args: argparse.Namespace) -> int:
    if args.collection not in ALLOWED_COLLECTIONS:
        _eprint(
            f"[qmd:error:invalid_collection] 不支持的集合 {args.collection!r}，"
            f"仅支持: {', '.join(ALLOWED_COLLECTIONS)}"
        )
        return 2

    info = inspect_state(args.root)
    setup_cmd = _qmd_cmd("setup", args.root, paths=info.paths)
    sync_cmd = _qmd_cmd("sync", args.root, paths=info.paths)
    bm25_sync_cmd = _qmd_cmd("sync --no-embed", args.root, paths=info.paths)
    if info.state == InstallState.NOT_INSTALLED:
        _eprint(f"[qmd:error:not_installed] 本地 .qmd/ 未安装，请先运行: {setup_cmd}")
        return 2
    if info.state == InstallState.INCOMPLETE:
        return _incomplete_error(info.paths, info.reason, info.detail, args.root)
    if info.state == InstallState.STALE_CONFIG:
        _eprint(
            f"[qmd:error:stale_config] {info.detail}，请先运行: {sync_cmd}"
            f"（仅用 BM25 时: {bm25_sync_cmd}）"
        )
        return 2
    if info.state == InstallState.NEEDS_EMBED:
        if cmd == "search":
            _eprint(
                f"[qmd:warn:needs_embed] {info.detail}"
                f"（BM25 仍可检索；需要向量时运行: {sync_cmd}，仅用 BM25 时运行: {bm25_sync_cmd}）"
            )
        elif info.db.vector_count == 0 or not info.db.exists:
            _eprint(f"[qmd:error:needs_embed] {info.detail}，请先运行: {sync_cmd}")
            return 2
        else:
            _eprint(
                f"[qmd:warn:needs_embed] 有 {info.db.pending_embed} 篇活跃文档尚未嵌入，"
                f"结果可能滞后，请运行: {sync_cmd}"
            )

    if cmd in ("vsearch", "query") and not getattr(args, "allow_download", False):
        req = required_model_uris(cmd, no_rerank=bool(getattr(args, "no_rerank", False)))
        miss = missing_models(info.paths.models_dir, req)
        if miss:
            _eprint(
                f"[qmd:error:model_missing] 缺少本地模型文件: {', '.join(miss)}。"
                "请显式传入 --allow-download 通过 resolveModelFile 按需补齐（不删已有缓存）"
            )
            return 2

    query_text = " ".join(args.terms).strip()
    if not query_text:
        _eprint("[qmd:error:invalid_args] 检索词不能为空")
        return 2

    assert info.runtime is not None
    col_flags = ["-c", "wiki", "-c", "raw"] if args.collection == "all" else ["-c", args.collection]
    opts: list[str] = []
    value_flags = (
        ("-n", args.n),
        ("--min-score", args.min_score),
        ("--format", args.format),
        ("--candidate-limit", getattr(args, "candidate_limit", None)),
    )
    for flag, val in value_flags:
        if val is not None:
            opts.extend([flag, str(val)])
    bool_flags = (
        ("--json", "json"),
        ("--files", "files"),
        ("--full", "full"),
        ("--full-path", "full_path"),
        ("--line-numbers", "line_numbers"),
        ("--all", "all"),
        ("--no-gpu", "no_gpu"),
        ("--no-rerank", "no_rerank"),
        ("--explain", "explain"),
    )
    for flag, attr in bool_flags:
        if getattr(args, attr, False):
            opts.append(flag)

    res = _run_qmd(
        info.paths,
        str(info.runtime["node_path"]),
        [cmd, *col_flags, *opts, query_text],
        force_cpu=bool(args.no_gpu),
    )
    return res.returncode


def _cmd_status(args: argparse.Namespace) -> int:
    info = inspect_state(args.root)
    payload = {
        "state": info.state.value,
        "reason": info.reason,
        "detail": info.detail,
        "package": QMD_PACKAGE_SPEC,
        "root": str(info.paths.root),
        "qmd_dir": str(info.paths.qmd_dir),
        "config_yml": str(info.paths.config_yml),
        "sqlite_db": str(info.paths.sqlite_db),
        "models_dir": str(info.paths.models_dir),
        "embed_model": EMBED_MODEL_URI,
        "runtime": info.runtime,
        "collections": info.db.collections,
        "active_docs": info.db.active_docs,
        "vector_count": info.db.vector_count,
        "pending_embed": info.db.pending_embed,
        "missing_vsearch_models": missing_models(
            info.paths.models_dir, required_model_uris("vsearch")
        ),
        "missing_query_models": missing_models(
            info.paths.models_dir, required_model_uris("query")
        ),
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"state: {info.state.value} ({info.detail})")
    print(f"qmd_dir: {info.paths.qmd_dir}")
    print(f"config: {info.paths.config_yml}")
    print(f"sqlite: {info.paths.sqlite_db}")
    print(f"embed_model: {EMBED_MODEL_URI}")
    if info.runtime:
        print(
            f"node: {info.runtime.get('node_path')} "
            f"(v{info.runtime.get('node_version')}, ABI {info.runtime.get('node_abi')})"
        )
    if info.db.exists:
        cols = ", ".join(f"{k}={v}" for k, v in sorted(info.db.collections.items())) or "none"
        print(
            f"collections: {cols} (active={info.db.active_docs}, "
            f"vectors={info.db.vector_count}, pending_embed={info.db.pending_embed})"
        )
    sync_cmd = _qmd_cmd("sync", args.root, paths=info.paths)
    bm25_sync_cmd = _qmd_cmd("sync --no-embed", args.root, paths=info.paths)
    hints = {
        InstallState.NOT_INSTALLED: _qmd_cmd("setup", args.root, paths=info.paths),
        InstallState.INCOMPLETE: _reinstall_hint(info.paths, args.root),
        InstallState.STALE_CONFIG: f"{sync_cmd}（仅用 BM25 时: {bm25_sync_cmd}）",
        InstallState.NEEDS_EMBED: f"{sync_cmd}（仅用 BM25 时: {bm25_sync_cmd}）",
    }
    if info.state in hints:
        print(f"hint: {hints[info.state]}")
    return 0


def _add_search_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-c", "--collection", default="wiki", help="检索集合: wiki（默认）| raw | all"
    )
    parser.add_argument("-n", type=int, default=None, help="返回条数上限")
    parser.add_argument("--min-score", type=float, default=None, help="最低分数阈值")
    parser.add_argument(
        "--format", choices=("cli", "json", "files", "md", "csv", "xml"), default=None
    )
    for flag in ("--json", "--files", "--full", "--full-path", "--line-numbers", "--all", "--no-gpu"):
        parser.add_argument(flag, action="store_true")
    parser.add_argument("terms", nargs="+", help="检索问题或关键词")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Project-isolated QMD CLI wrapper for LLM Wiki."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Repository root (default: parent of scripts/).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_setup = sub.add_parser("setup", help="Install @tobilu/qmd into .qmd/ and build initial index.")
    p_setup.add_argument("--skip-embed", action="store_true")
    p_setup.add_argument("--skip-pull", action="store_true")
    p_setup.add_argument("--timeout", type=float, default=30.0)

    p_sync = sub.add_parser("sync", help="Sync index.yml and run incremental update + embed.")
    p_sync.add_argument("--no-embed", action="store_true")
    p_sync.add_argument("--force", action="store_true")
    p_sync.add_argument("--timeout", type=float, default=5.0)

    _add_search_args(sub.add_parser("search", help="BM25 keyword search (default collection: wiki)."))

    p_vs = sub.add_parser("vsearch", help="Vector semantic search (default Stage 3 entry).")
    _add_search_args(p_vs)
    p_vs.add_argument("--allow-download", action="store_true")

    p_q = sub.add_parser("query", help="Hybrid search with query expansion and LLM rerank.")
    _add_search_args(p_q)
    p_q.add_argument("--no-rerank", action="store_true")
    p_q.add_argument("-C", "--candidate-limit", type=int, default=None)
    p_q.add_argument("--explain", action="store_true")
    p_q.add_argument("--allow-download", action="store_true")

    p_st = sub.add_parser("status", help="Inspect isolated QMD state and index counts.")
    p_st.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = build_parser().parse_args(argv)
    if args.command == "setup":
        return _cmd_setup(args)
    if args.command == "sync":
        return _cmd_sync(args)
    if args.command in ("search", "vsearch", "query"):
        return _cmd_search_family(args.command, args)
    if args.command == "status":
        return _cmd_status(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
