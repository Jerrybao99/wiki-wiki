<!-- Visual assets live under .github/assets/ so Obsidian hides them by default -->
<p align="right">
  <a href="README.md">简体中文</a> · <strong>English</strong>
</p>

<p align="center">
  <img src="./.github/assets/hero-en.png" width="100%" alt="wiki-wiki = Obsidian + Agent: an AI-maintained interlinked Markdown wiki where AI handles upkeep and you collect, ask, and review">
</p>

# wiki-wiki

<p>
  <img src="https://img.shields.io/badge/License-MIT-d96b38?style=flat-square" alt="License: MIT">
  <img src="https://img.shields.io/badge/Python-3.10%2B%20(Zero%20Deps)-2563eb?style=flat-square" alt="Python 3.10+ Zero Dependencies">
  <img src="https://img.shields.io/badge/Obsidian-Vault-5b5bd6?style=flat-square" alt="Obsidian Vault">
  <img src="https://img.shields.io/badge/Agent-Local%20Coding%20Agents-0f9d76?style=flat-square" alt="Local AI Coding Agents">
</p>

[Four Core Folders](#four-core-folders) · [Data and Privacy Boundaries](#data-and-privacy-boundaries) · [Quick Setup](#quick-setup) · [First Run](#first-run) · [Full User Guide](user-guide.en.md)

> [!NOTE]
> **Language & Runtime Contract**: Full English documentation is available here and in [user-guide.en.md](user-guide.en.md). The default agent workflows (`.agents/`), Obsidian review board (`review-board.base`), and validator-checked `02-wiki/index.md` section headings currently use Chinese literals (listed in [Required Runtime Literals](user-guide.en.md#required-runtime-literals)). Keep those literals intact when running the built-in validator.

Maintaining a personal wiki by hand breaks down under upkeep overhead, while query-time RAG workflows (uploading files for one-off Q&A) retrieve chunks per question and rarely turn what you read into a durable, cross-linked structure.

<p align="center">
  <img src="./.github/assets/rag-vs-wiki-en.svg" width="100%" alt="Query-time RAG vs wiki-wiki: query-time RAG retrieves chunks ad hoc per question; wiki-wiki lets an AI compile raw sources into a persistent interlinked wiki with cited Q&A write-back and on-demand outputs">
</p>

Inspired by Andrej Karpathy's [LLM Wiki concept](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f), **wiki-wiki** puts an AI-maintained Markdown wiki between your raw sources and your reading. When new material arrives, your agent archives the original file, compiles it into interlinked pages (overviews, concepts, entities, comparisons, and sources), flags contradictions with provenance tags, and updates the local index and log. You focus on choosing sources, asking questions, and reviewing what the agent writes.

The workflow rules live in [AGENTS.md](AGENTS.md) and `.agents/`, backed by zero-dependency Python verification scripts. Any local AI coding agent that can read project instructions, edit local files, and run Python commands (such as Antigravity, Claude Code, Codex, Grok Build, OpenCode, DeepSeek Harness, WorkBuddy, Kimi Code, or GLM clients) works alongside Obsidian. On first use, confirm that your agent has loaded `AGENTS.md` from the repository root.

> [!TIP]
> **Prefer a guided setup?** Hand this `README.en.md` to your AI agent and ask it to walk you through environment checks and initialization. Keep Obsidian UI settings manual inside the Obsidian app—do not let an agent edit `.obsidian/` while Obsidian is running.

## Four Core Folders

<p align="center">
  <img src="./.github/assets/pipeline-en.svg" width="100%" alt="Four-folder pipeline: 00-inbox for quick capture, 01-raw for read-only archive with SHA256 verification on originals, 02-wiki for AI-maintained interlinked notes, 03-outputs for on-demand deliverables">
</p>

- `00-inbox/` (Inbox): Temporary drop zone for web clips, rough notes, and unprocessed PDFs.
- `01-raw/` (Read-Only Archive): Flat archive for original sources. Top-level `*.md` and `*.pdf` files are hashed with SHA256 in `.manifest.json` so validation detects unexpected edits; image attachments live separately in `01-raw/assets/images/` and are not individually hashed.
- `02-wiki/` (Structured Wiki): Interlinked Markdown pages maintained by AI across five page types, paired with `index.md` and `log.md`.
- `03-outputs/` (On-Demand Deliverables): Reports, handbooks, Marp slide decks, or Canvas boards synthesized from `02-wiki/` when a topic matures.

## Data and Privacy Boundaries

> [!IMPORTANT]
> - **Git ignore boundary**: `.gitignore` excludes personal content inside `00-inbox/`, `01-raw/`, `02-wiki/`, and `03-outputs/`, along with the three local tracking files (`.manifest.json`, `index.md`, `log.md`), `.obsidian/`, and `.trash/`. Remember that `.gitignore` never removes already-tracked files or past Git history—never run `git add -f` on personal notes, and always check `git status` before pushing to a public remote.
> - **External service boundary**: When you use cloud AI agents, the Web Clipper interpreter, or cloud sync services, the content you process is transmitted to those providers. Review their privacy terms before enabling automatic processing.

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

The agent hashes the file for deduplication, checks for remote images or web-clipper clutter, archives the original into `01-raw/`, and presents key takeaways plus a proposed page list. It waits for your confirmation before writing to `02-wiki/` and running verification. A typical first ingest produces:

```text
01-raw/
  ├── .manifest.json                  # Tracks source path & SHA256
  └── 2026-12-26-example-article.md   # Archived read-only original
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

Licensed under the [MIT License](LICENSE). Third-party product names and remote badge graphics remain the property of their respective owners, are excluded from this repository's MIT License, and are cited solely for compatibility context without implying endorsement. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for AI-assisted visual asset disclosures.
