<!-- GitHub prefixes named anchors with user-content-. Keep each target inside its panel so the browser opens it. -->
<details name="wiki-language" lang="en">
<summary><strong>English</strong></summary>
<p align="right">
  <a name="wiki-en"></a><a href="#user-content-wiki-zh">简体中文</a> · <strong>English</strong>
</p>

<p align="center">
  <img src="./.github/assets/hero-en.png" width="100%" alt="wiki-wiki = Obsidian + Agent: an AI-maintained interlinked Markdown wiki where AI handles upkeep and you collect, ask, and review">
</p>

# wiki-wiki

<p>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MITNC--1.1-d96b38?style=flat-square" alt="License: MITNC-1.1 (No Capture)"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B%20(Zero%20Deps)-2563eb?style=flat-square" alt="Python 3.10+ Zero Dependencies">
  <img src="https://img.shields.io/badge/Obsidian-Vault-5b5bd6?style=flat-square" alt="Obsidian Vault">
  <img src="https://img.shields.io/badge/Agent-Local%20Coding%20Agents-0f9d76?style=flat-square" alt="Local AI Coding Agents">
</p>

[Four Core Folders](#four-core-folders) · [Data and Privacy Boundaries](#data-and-privacy-boundaries) · [Quick Setup](#quick-setup) · [First Run](#first-run) · [Full User Guide](user-guide.en.md)

> ℹ️ **Note — Language & Runtime Contract**: Full English documentation is available here and in [user-guide.en.md](user-guide.en.md). The default agent workflows (`.agents/`), Obsidian review board (`review-board.base`), and validator-checked `02-wiki/index.md` section headings currently use Chinese literals (listed in [Required Runtime Literals](user-guide.en.md#required-runtime-literals)). Keep those literals intact when running the built-in validator.

Maintaining a personal wiki by hand breaks down under upkeep overhead, while query-time RAG workflows (uploading files for one-off Q&A) retrieve chunks per question and rarely turn what you read into a durable, cross-linked structure.

<p align="center">
  <img src="./.github/assets/rag-vs-wiki-en.svg" width="100%" alt="Query-time RAG vs wiki-wiki: query-time RAG retrieves chunks ad hoc per question; wiki-wiki lets an AI compile raw sources into a persistent interlinked wiki with cited Q&A write-back and on-demand outputs">
</p>

Inspired by Andrej Karpathy's [LLM Wiki concept](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f), **wiki-wiki** puts an AI-maintained Markdown wiki between your raw sources and your reading. When new material arrives, your agent archives the original file, compiles it into interlinked pages (overviews, concepts, entities, comparisons, and sources), flags contradictions with provenance tags, and updates the local index and log. You focus on choosing sources, asking questions, and reviewing what the agent writes.

The workflow rules live in [AGENTS.md](AGENTS.md) and `.agents/`, backed by zero-dependency Python verification scripts. Any local AI coding agent that can read project instructions, edit local files, and run Python commands (such as Antigravity, Claude Code, Codex, Grok Build, OpenCode, DeepSeek Harness, WorkBuddy, Kimi Code, or GLM clients) works alongside Obsidian. On first use, confirm that your agent has loaded `AGENTS.md` from the repository root.

> 💡 **Tip — Prefer a guided setup?** Hand the English section of `README.md` to your AI agent and ask it to walk you through environment checks and initialization. Keep Obsidian UI settings manual inside the Obsidian app—do not let an agent edit `.obsidian/` while Obsidian is running.

## Four Core Folders

<p align="center">
  <img src="./.github/assets/pipeline-en.svg" width="100%" alt="Four-folder pipeline: 00-inbox for quick capture, 01-raw for read-only archive with SHA256 verification on originals, 02-wiki for AI-maintained interlinked notes, 03-outputs for on-demand deliverables">
</p>

- `00-inbox/` (Inbox): Temporary drop zone for web clips, rough notes, and unprocessed PDFs. Before archiving into `01-raw/`, just drop fluff or duplicate reposts, clear out page clutter, and add missing source info to keep basic quality intact. No manual editing or splitting is needed; AI handles synthesis and linking in `02-wiki/`.
- `01-raw/` (Read-Only Archive): Read-only archive for original sources, bucketed by `YYYY/MM/` by default. Archived `*.md` and `*.pdf` files are hashed with SHA256 in `.manifest.json` so validation detects unexpected edits; image attachments live separately in `01-raw/assets/images/`.
- `02-wiki/` (Structured Wiki): Interlinked Markdown pages maintained by AI across five page types, paired with `index.md` and `log.md`.
- `03-outputs/` (On-Demand Deliverables): Reports, handbooks, Marp slide decks, or Canvas boards synthesized from `02-wiki/` when a topic matures.

This pipeline is designed for material that benefits from multi-source cross-checking, provenance tracking, and long-term synthesis—you do not need to send every file through it. Personal handbooks, SOPs, and checklists that you open daily and edit in place rely on linear reading and quick updates, so keep maintaining them directly as living documents instead of breaking them into `02-wiki/` only to re-export a copy. For how to split the two tracks, see [Wiki Pages vs. Living Handbooks](user-guide.en.md#wiki-pages-vs-living-handbooks) in the user guide.

## Data and Privacy Boundaries

> ❗ **Important**
>
> - **Git ignore boundary**: `.gitignore` excludes personal content inside `00-inbox/`, `01-raw/`, `02-wiki/`, and `03-outputs/`, along with the three local tracking files (`.manifest.json`, `index.md`, `log.md`), `.obsidian/`, and `.trash/`. Remember that `.gitignore` never removes already-tracked files or past Git history—never run `git add -f` on personal notes, and always check `git status` before pushing to a public remote.
> - **External service boundary**: When you use cloud AI agents, the Web Clipper interpreter, or cloud sync services, the content you process is transmitted to those providers. Review their privacy terms before enabling automatic processing. Client examples indicate technical compatibility only. Before submitting framework content to third-party AI services, review their retention and training settings and see [LICENSE](LICENSE) §2(d).

## Quick Setup

| Requirement | Version / Scope | Notes |
| :-- | :-- | :-- |
| OS | macOS / Windows / Linux | Core scripts and QMD BM25 smoke tests are CI-tested on Linux and Windows, with macOS verified locally. Optional QMD vector search supports macOS (x64 / arm64), Linux, and Windows x64; Windows ARM64 is not supported |
| Git | Any recent version | Clone and pull framework updates |
| Python | `3.10+` | Runs local verification scripts with zero third-party packages (`python3` on macOS/Linux, `python` or `py -3` on Windows) |
| Obsidian | Latest | Vault browsing, backlinks, and the Bases review board |
| AI Agent | Local coding agent | Must read project rules (`AGENTS.md`), access local files, and run Python scripts (e.g., Antigravity, Claude Code, Codex, OpenCode; optional web capture and Canvas generation require extra tools) |

### 1. Clone and Open in Obsidian

```bash
git clone https://github.com/Jerrybao99/wiki-wiki.git
cd wiki-wiki
```

Open Obsidian, choose **Open folder as vault**, and point it to the repository root.

### 2. Configure 3 Required Obsidian Settings

- **Settings → Files and links → Default location for new attachments**: set to `01-raw/assets/images`.
- **Settings → Files and links**: enable **Automatically update internal links**.
- **Settings → Core plugins**: enable **Bases** and **Properties view**.

### 3. Initialize Local Tracking Files and Run Verification

macOS / Linux:

```bash
python3 scripts/verify_wiki.py --init
```

Windows PowerShell:

```powershell
python scripts/verify_wiki.py --init
```

This creates the three local tracking files (`01-raw/.manifest.json`, `02-wiki/index.md`, and `02-wiki/log.md` without overwriting existing data) and validates the vault skeleton. Once you see `fail=0`, you are ready to go.

## First Run

Open the repository in your local AI agent and confirm it has read [AGENTS.md](AGENTS.md). Drop your first article, note, or PDF into `00-inbox/`, then talk to your agent in plain language:

### Ingest a New Source

> Please ingest the article I just saved in `00-inbox/`.

The agent hashes the file for deduplication, checks for remote images or web-clipper clutter, archives the original into `01-raw/`, and shares key takeaways plus a proposed page list. Only after you confirm does it write to `02-wiki/`, run verification, and list the unreviewed pages for sign-off in [review-board.base](review-board.base). A typical first ingest produces:

```text
01-raw/
  ├── .manifest.json                        # Tracks source path & SHA256
  └── 2026/12/2026-12-26-example-article.md # Archived read-only original
02-wiki/
  ├── 02-concepts/概念_示例机制.md     # New or updated concept page (reviewed: false)
  ├── 05-sources/来源_示例文章.md      # Source summary card (reviewed: false)
  ├── index.md                        # Updated wiki index
  └── log.md                          # Appended ingest log entry
```

### Query Across Your Wiki

> Using what is already in my wiki, outline how this topic evolved and compare the main approaches.

The agent scans `index.md`, reads the relevant pages in full, cites vault facts separately from outside model knowledge, and logs the query. If an analysis has lasting value, it asks before saving it as a new wiki page.

### Run a Health Check (Lint)

> Run a full lint check on my wiki—flag contradictions, orphan pages, or fragmented tags.

Trigger linting manually when needed (about once every 5 ingests). Mechanical issues on unreviewed pages are fixed automatically, factual suspects are reported for inspection, and judgment calls are listed for your approval.

## Full User Guide

Daily workflows, content reliability safeguards, review checklists, verification scripts, Obsidian/Web Clipper setup, and optional add-ons live in [user-guide.en.md](user-guide.en.md) (Chinese edition: [user-guide.md](user-guide.md)):

- [Folders and Guardrails](user-guide.en.md#folders-and-guardrails)
- [Daily Workflow](user-guide.en.md#daily-workflow)
- [Reviewing AI-Written Pages](user-guide.en.md#reviewing-ai-written-pages)
- [Prompt Cheat Sheet](user-guide.en.md#prompt-cheat-sheet)
- [Local Verification and Troubleshooting](user-guide.en.md#local-verification-and-troubleshooting)
- [App Configuration](user-guide.en.md#app-configuration)
- [Optional Enhancements: Galaxy View, QMD Semantic Search, and IDE Icons](user-guide.en.md#optional-enhancements)
- [Appendix: Customizing Rules, Migrating Legacy Vaults, and Design Origins](user-guide.en.md#appendix)

## Acknowledgments and License

Built on Andrej Karpathy's [LLM Wiki concept](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) and adapted from several community implementations (see [Design Origins and Reference Repositories](user-guide.en.md#design-origins-and-reference-repositories) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

This framework is distributed under the [MIT + No Capture License (MITNC-1.1)](LICENSE), a source-available license that does not meet the OSI Open Source Definition. `NC` stands for **No Capture**—commercial use is permitted for non-Excluded Parties subject to the license terms. This license applies to framework materials distributed with this repository to the extent of the maintainer's rights; personal notes and independent works merely stored in the vault folders do not automatically inherit it.

Under Section 2(d), independent non-Excluded users may submit covered material to their chosen AI services for their own non-Excluded purposes, while the license limits what those services may do with the submitted material. See Section 1 for redistribution and notice requirements. Earlier versions released under the MIT License remain subject to their original terms; this licensing change is not retroactive.

Upstream code retains its original license. Third-party product names and remote badge graphics remain the property of their respective owners and are excluded from this repository's MITNC-1.1 license; they are cited solely for identification and compatibility context without implying endorsement. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for upstream attributions and AI-assisted visual asset disclosures.

</details>

<details name="wiki-language" lang="zh-CN" open>
<summary><strong>简体中文</strong></summary>
<p align="right">
  <a name="wiki-zh"></a><strong>简体中文</strong> · <a href="#user-content-wiki-en">English</a>
</p>

<p align="center">
  <img src="./.github/assets/hero.png" width="100%" alt="wiki-wiki = Obsidian + Agent：把资料交由 AI 持续整理为互联 Markdown 知识库，维护交给 AI，你只管收集、提问与验收">
</p>

# wiki-wiki

<p>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MITNC--1.1-d96b38?style=flat-square" alt="许可：MITNC-1.1（No Capture）"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B%20(Zero%20Deps)-2563eb?style=flat-square" alt="Python 3.10+ 零第三方依赖">
  <img src="https://img.shields.io/badge/Obsidian-Vault-5b5bd6?style=flat-square" alt="Obsidian Vault">
  <img src="https://img.shields.io/badge/Agent-Local%20Coding%20Agents-0f9d76?style=flat-square" alt="支持本地 AI Agent">
</p>

[四个核心文件夹](#四个核心文件夹) · [数据与隐私边界](#数据与隐私边界) · [快速配置](#快速配置) · [立即使用](#立即使用) · [完整使用指南](user-guide.md)

传统 Wiki 的主要门槛在于后期维护耗时；而仅在查询时临时检索片段的 RAG 工作流（如上传文件临时问答），每次提问都要重新找片段，读过的资料不容易沉淀成长期互联的知识结构。

<p align="center">
  <img src="./.github/assets/rag-vs-wiki.svg" width="100%" alt="查询式 RAG 与 wiki-wiki 对比：仅在查询时检索的 RAG 按次取片段并临时拼答；wiki-wiki 由 AI 持续整理为互联 Wiki，支持溯源问答回写与按需产出 Outputs 成品">
</p>

基于 Andrej Karpathy 的 [LLM Wiki 构想](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)，**wiki-wiki** 在原始资料和你之间加了一层由 AI 持续维护的 Markdown 知识库。新资料进入后，AI 负责归档原稿、拆解为综述/概念/实体/比较/来源五类互联页面、标出出处与观点冲突，并同步更新索引与日志；你负责选源、提问和验收把关。

整套工作流写在仓库根目录的 [AGENTS.md](AGENTS.md) 与 `.agents/` 中，搭配零第三方依赖的 Python 本地校验脚本运行。只要你使用的本地 AI Agent 支持读取项目规则、读写本地文件并执行 Python 命令（例如 Antigravity、Claude Code、Codex、Grok Build、OpenCode、DeepSeek Harness、WorkBuddy、Kimi Code、GLM 等客户端），都可以配合 Obsidian 使用；首次使用时请确认 Agent 已读取根目录的 `AGENTS.md`。

> 💡 **提示：不想自己逐条看文档？** 可以把这份 `README.md` 交给你的 AI Agent，让它带着你检查环境并跑完初始化自检。Obsidian 界面里的设置仍需由你在客户端中手动修改，不要让 AI 直接改写运行中的 `.obsidian/`。

## 四个核心文件夹

<p align="center">
  <img src="./.github/assets/pipeline.svg" width="100%" alt="四个文件夹流转：00-inbox 随手收集、01-raw 只读归档并检测原稿 SHA256、02-wiki AI 编织、03-outputs 按需交付；人类负责选源、核验、提问，AI 负责归档、互链、校验">
</p>

- `00-inbox/`（收件箱）：临时存放网页剪藏、零散笔记和待处理 PDF。归档进 `01-raw/` 前，只需筛掉水文和重复内容，删掉广告和页脚等无关信息并补上出处，保证基本质量即可；不用提前精编或拆分，后续的整理和关联交给 AI 在 `02-wiki/` 里完成。
- `01-raw/`（原文归档）：默认按 `YYYY/MM/` 时间分桶归档原稿，登记 SHA256 哈希以便校验检测改动；图片附件单独存放在 `01-raw/assets/images/`。
- `02-wiki/`（结构化知识页）：由 AI 维护综述、概念、实体、比较、来源五类互联页面，并同步本地 `index.md` 与 `log.md`。
- `03-outputs/`（按需成品）：主题成熟后基于 `02-wiki/` 生成报告、手册、Marp 幻灯片或 Canvas 白板。

这套流转适合处理需要多源印证、溯源和长期沉淀的资料，不必把所有文件都送进整条链路。个人工作手册、SOP 或操作清单这类每天翻看、随时原地修改的文档，重点是一页直读和方便更新，直接当作活文档维护即可，不必拆散放进 `02-wiki/` 再重新导出成品；具体边界与分流方式见使用指南的「[Wiki 与活手册的分工](user-guide.md#wiki-与活手册的分工)」。

## 数据与隐私边界

> ❗ **重要**
>
> - **Git 忽略边界**：仓库默认通过 `.gitignore` 忽略 `00-inbox/`、`01-raw/`、`02-wiki/`、`03-outputs/` 内的个人内容、三份本地记录文件（`.manifest.json`、`index.md`、`log.md`）以及 Obsidian 的 `.obsidian/` 和 `.trash/`。`.gitignore` 不会撤回已被 Git 跟踪的文件或历史提交；请勿对个人知识执行 `git add -f`，向公开远程推送前请先检查 `git status`。
> - **外部服务数据流向**：使用云端 AI Agent、Web Clipper 解释器或第三方同步服务时，你选中处理的内容会发送到对应服务商，请按自身隐私需求评估后再开启。客户端示例仅说明技术兼容性。向第三方 AI 服务提交本框架内容时，请核对其数据留存与训练设置，并参阅 [LICENSE](LICENSE) §2(d)。

## 快速配置

| 依赖 | 要求 | 备注 |
| :-- | :-- | :-- |
| 操作系统 | macOS / Windows / Linux | 核心脚本与 QMD 冒烟测试的 CI 覆盖 Linux 与 Windows，macOS 已在本机实测；可选 QMD 向量检索支持 macOS（x64 / arm64）、Linux 与 Windows x64，暂不支持 Windows ARM64 |
| Git | 任意版本 | 克隆与更新框架骨架 |
| Python | `3.10+` | 运行本地校验脚本，零第三方依赖（macOS 用 `python3`，Windows 用 `python` 或 `py -3`） |
| Obsidian | 最新版 | 知识库浏览、双链维护与审核看板 |
| AI Agent | 本地编码 Agent | 需支持读取项目规则（`AGENTS.md`）、读写本地文件与执行 Python 命令（如 Antigravity、Claude Code、Codex、OpenCode 等；网页抓取与 Canvas 生成等扩展能力依赖额外工具） |

### 1. 克隆仓库并用 Obsidian 打开

```bash
git clone https://github.com/Jerrybao99/wiki-wiki.git
cd wiki-wiki
```

在 Obsidian 中选择「打开本地仓库」并指向仓库根目录。

### 2. 完成 Obsidian 必填 3 项设置

- 「设置 → 文件与链接 → 附件默认存放路径」设为 `01-raw/assets/images`。
- 「设置 → 文件与链接」开启「始终更新内部链接」。
- 「设置 → 核心插件」开启 **Bases** 和 **属性（Properties / 英文界面为 Properties view）**。

### 3. 初始化并自检

macOS / Linux：

```bash
python3 scripts/verify_wiki.py --init
```

Windows PowerShell：

```powershell
python scripts/verify_wiki.py --init
```

该命令会在本机补齐三份本地基础记录文件（`01-raw/.manifest.json`、`02-wiki/index.md`、`02-wiki/log.md`，不覆盖已有文件）并执行全库结构校验；看到 `fail=0` 即可开始使用。

## 立即使用

在 Agent 中打开本仓库，把第一篇文章、笔记或 PDF 放进 `00-inbox/` 后，直接像平时聊天一样提需求即可（Agent 会按 [AGENTS.md](AGENTS.md) 自动路由到对应工作流）：

### 入库新资料

> 帮我把收件箱里刚存的那篇文章入库一下。

AI 会先查重并检查远程配图、译文和剪藏杂讯，将原文只读归档后向你汇报要点与拟改清单。等你确认后，它才会写入 `02-wiki/`、跑完校验，并列出待核验页面提醒你到 [review-board.base](review-board.base) 审阅打勾。一次典型入库后，本机新增或更新的文件如下：

```text
01-raw/
  ├── .manifest.json                          # 登记原稿路径与 SHA256
  └── 2026/12/2026-12-26-example-article.md   # 只读原稿
02-wiki/
  ├── 02-concepts/概念_示例机制.md       # 新建或扩展的概念页（reviewed: false）
  ├── 05-sources/来源_示例文章.md        # 单篇来源摘要页（reviewed: false）
  ├── index.md                          # 追加页面索引条目
  └── log.md                            # 追加本次 ingest 记录
```

### 基于知识库提问

> 结合我之前存过的资料，帮我梳理一下这个主题的脉络，顺便对比下这几种做法的异同。

AI 会先扫索引再通读相关页面溯源作答，并把库内结论与库外补充明确分开；如果聊出了有长期价值的结论，经你同意再沉淀成新页面。

### 定期健康体检

> 帮我给知识库做一次全面体检，看看有没有矛盾、孤立页或者可以合并的标签。

按需发起即可（建议每累计入库约 5 篇做一次）——未核验页面的机械格式问题自动修好，可疑事实只报告，涉及观点冲突和取舍的内容列成清单等你拍板。

## 完整使用指南

日常用法、内容质量保障、验收方法、本地校验与排障、软件配置以及可选增强统一收在根目录的 [user-guide.md](user-guide.md)（英文版见 [user-guide.en.md](user-guide.en.md)）：

- [目录与边界](user-guide.md#目录与边界)
- [日常怎么用](user-guide.md#日常怎么用)
- [如何验收页面](user-guide.md#如何验收页面)
- [常用对话速查](user-guide.md#常用对话速查)
- [本地校验与排障](user-guide.md#本地校验与排障)
- [软件配置](user-guide.md#软件配置)
- [可选增强：可视化、QMD 本地语义检索与 IDE 图标](user-guide.md#可选增强)
- [附录：AI 规则维护、旧版 Vault 迁移与设计来源](user-guide.md#附录)

## 致谢与许可

本项目基于 Andrej Karpathy 的 [LLM Wiki 构想](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)，并参考改造了多个社区实践方案（详见 [设计来源与参考仓库](user-guide.md#设计来源与参考仓库) 与 [第三方许可声明](THIRD_PARTY_NOTICES.md)）。

本框架采用 [MIT + No Capture License（MITNC-1.1）](LICENSE)，属于源码可用许可，不符合 OSI 开源定义。`NC` 指 **No Capture（防止知识攫取）**，并非禁止商用，未被排除的主体可在遵守许可条款的前提下商用。本许可适用于随仓库发布且维护者有权许可的框架材料；仅因使用本框架而存入知识目录的个人资料与独立创作内容，不会自动适用本许可。

根据许可 §2(d)，独立且未被排除的用户可为自身非排除目的，将受覆盖材料提交给自选 AI 服务；许可对服务商处理这些材料的权限另有限定。再分发与声明保留要求见 §1。此前已按 MIT License 发布的版本继续适用其原有许可，本次变更不追溯既往发布。

上游代码保留其原有许可。文中提及的第三方产品名称与远程徽章资源归各自权利人所有，不在本仓库 MITNC-1.1 许可范围内，仅用于识别与说明兼容性，不代表官方背书；上游归属与头图视觉素材的 AI 辅助生成说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

</details>
