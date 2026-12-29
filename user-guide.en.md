<p align="right">
  <a href="user-guide.md">简体中文</a> · <strong>English</strong>
</p>

# wiki-wiki User Guide

> [The English README](README.md#user-content-wiki-en) gets your vault running in five minutes; this guide is your day-to-day reference for workflows, review, troubleshooting, and optional add-ons (agent rules live in [AGENTS.md](AGENTS.md) and `.agents/`).
>
> Commands below use `python3` (substitute `python` or `py -3` on Windows). Core scripts are CI-tested on Linux and Windows, with macOS verified locally.

[Folders and Guardrails](#folders-and-guardrails) · [Daily Workflow](#daily-workflow) · [Reviewing AI-Written Pages](#reviewing-ai-written-pages) · [Prompt Cheat Sheet](#prompt-cheat-sheet) · [Local Verification and Troubleshooting](#local-verification-and-troubleshooting) · [App Configuration](#app-configuration) · [Optional Enhancements](#optional-enhancements) · [Appendix](#appendix)

> [!NOTE]
> - **Language & runtime contract**: Default `.agents/` workflows, `review-board.base`, and checked `index.md` headings currently use Chinese literals (see [Required Runtime Literals](#required-runtime-literals)).
> - **Ignore & data boundaries**: `.gitignore` excludes personal content in the four knowledge folders, the three local tracking files (`.manifest.json`, `index.md`, `log.md`), plus `.obsidian/`, `.trash/`, and `.qmd/` (does not affect already-tracked files or history—check `git status` before pushing). Cloud AI, the Web Clipper interpreter, and cloud sync send processed content to their providers.
> - **Multi-device sync**: Obsidian Sync skips dotfiles like `01-raw/.manifest.json` by default—back up or sync it separately across machines, and build `.qmd/` independently on each device.

## Folders and Guardrails

### Folder Roles and Five Wiki Page Types

`01-raw/` stays free of topic subfolders (including `references`, etc.). New originals are archived by default under `01-raw/YYYY/MM/YYYY-MM-DD-slug.md/.pdf` (creating the `YYYY/MM/` folder automatically if missing), while remaining backward-compatible with `01-raw/YYYY/` and legacy flat top-level files. Flat and time-bucketed files can coexist with zero migration; filenames must remain globally unique (case-insensitive), and once logged in `.manifest.json` a file must not be moved across buckets or back to the top level.

Organization happens inside `02-wiki/`, split into five page types backed by tags, `index.md`, `log.md`, and per-page `summary` fields:

| Folder | `type` | Purpose |
| :-- | :-- | :-- |
| `02-wiki/01-overview/` | `overview` | Topic map and high-level synthesis (MOC) |
| `02-wiki/02-concepts/` | `concept` | Atomic concept, framework, or technical mechanism |
| `02-wiki/03-entities/` | `entity` | Profile for a person, organization, tool, project, or book |
| `02-wiki/04-comparisons/` | `comparison` | Side-by-side comparison of competing approaches or viewpoints |
| `02-wiki/05-sources/` | `source` | Structured summary and citation card for a single raw source |

### Four Safeguards for Content Reliability

To keep original sources intact and every synthesized claim traceable, the repository builds in four safeguards:

- **Read-only raw convention with SHA256 detection**: Archived `*.md` and `*.pdf` originals under `01-raw/` are hashed into `.manifest.json` at archival time. Running `verify_wiki.py` recomputes SHA256 to detect unexpected edits (this is verification-time detection, not an OS-level write lock; image attachments live separately in `01-raw/assets/images/`).
- **Human review gate**: Any `02-wiki/` page created or updated by AI must have `reviewed: false`. Only you flip it to `true` after reviewing it in [review-board.base](review-board.base).
- **Contradictions preserved, never silently overwritten**: Conflicting claims are placed side by side inside `> [!contradiction]` callouts and tagged with `"矛盾"`. Superseded conclusions stay in place under `> **Status: Outdated (YYYY-MM-DD)**` or `> **Status: Disputed**`.
- **Zero-dependency Python checks**: Three standard-library scripts guard structure (`verify_wiki.py`), factual candidates (`check_evidence.py`), and mechanical Markdown style (`check_style.py`). Ingest runs structure and evidence checks; lint runs all three (see [Local Verification and Troubleshooting](#local-verification-and-troubleshooting)).

### Wiki Pages vs. Living Handbooks

The safeguards above—SHA256-hashed originals, review gates, and dated output snapshots—are built to turn multi-source raw material into a traceable knowledge graph. They do not mean every file in your vault has to pass through `00-inbox/ → 01-raw/ → 02-wiki/ → 03-outputs/`. Personal handbooks, SOPs, and checklists that you consult daily and edit in place serve a different goal: linear reading and low-friction updates.

| Dimension | Living Handbooks (Playbooks / SOPs / Checklists) | `02-wiki/` Pages |
| :-- | :-- | :-- |
| Primary goal | Fast lookup and step-by-step execution | Cross-source synthesis, concept reuse, and long-term compounding |
| Structure | Linear and self-contained, keeping workflow context intact | Interlinked graph split across five structured page types |
| Update style | Edited in place to keep one current working version | Incrementally compiled from new originals, preserving provenance and conflicts |

Split your material by how it evolves, and bridge the two tracks lightly when useful:

- **Keep living handbooks intact**: Distilled personal playbooks and operational checklists that change frequently work best as single, editable documents. Splitting procedural steps into atomic notes breaks workflow context, and running every small edit through archival, review, and re-export adds unnecessary friction.
- **Send multi-source and complex material through the Wiki pipeline**: External articles, multi-source research, dense theory, and contested topics benefit most from `00-inbox/ → 01-raw/ → 02-wiki/`. Provenance checks, contradiction markers, and cross-linking pay off here, and mature topics can later feed `03-outputs/`.
- **Bridge lightly when you want cross-pollination**: If you want lessons from a handbook to connect with external sources or appear in `query` results, you do not need to dismantle the whole document. Extract only individual principles that recur across domains, or archive an occasional milestone snapshot once a handbook stabilizes—then fold any new insights from the wiki straight back into your living handbook.

### Required Runtime Literals

Even if you prompt your AI agent in English and write English wiki bodies, `scripts/verify_wiki.py`, `review-board.base`, and the default workflows currently rely on the following exact literals. The Scope column states what the scripts actually check; everything else is a workflow convention the agent must still follow.

| Mechanism | Literal(s) | Scope |
| :-- | :-- | :-- |
| `02-wiki/index.md` H2 headings (exact order) | `## 综述`, `## 概念`, `## 实体`, `## 比较`, `## 来源` | Checked strictly by `verify_wiki.py` |
| Contradiction tag & callout (paired) | `矛盾` + `> [!contradiction]` | Pairing checked by `verify_wiki.py`; `review-board.base` only filters on the `矛盾` tag or `superseded` status |
| Ingest operation type | `## [YYYY-MM-DD] ingest \| …` | Required: `verify_wiki.py` only collects raw paths from `ingest` headings and the `- Raw:` lines under them |
| Raw source line / no-material marker | `- Raw:` / `no material:` | Every `ingested` or `no_material` manifest path must appear in an `ingest` entry (a `- Raw:` line, the heading, or a `no material:` heading); the script does not check which form matches which status, so follow the workflow form |
| Other operation types | `query`, `lint`, `migrate`, `output` | Workflow convention; any `## [YYYY-MM-DD]` heading is checked only for a valid date and chronological order |

## Daily Workflow

After cloning and running `python3 scripts/verify_wiki.py --init`, daily work cycles through five steps: **Capture → Ingest → Review → Query & Outputs → Lint**.

### 1. Capture into `00-inbox/`

Follow one simple rhythm here: **capture with zero friction, and do a light quality pass only right before ingest**.

Drop useful web pages, PDFs, or rough thoughts straight into `00-inbox/` without formatting, filing, or tagging in the moment—keep clipping effortless: save web pages via **Obsidian Web Clipper**, drag in PDFs, or paste a URL to your agent using the bundled [`defuddle`](.agents/skills/defuddle/SKILL.md) skill. After clipping a web page, run the Obsidian attachment-download shortcut to save remote images locally into `01-raw/assets/images/` (`Cmd+Shift+D` / `Ctrl+Shift+D` recommended).

Right before running `ingest` and archiving into `01-raw/`, do a basic quality pass inside `00-inbox/` by source type—**the goal is a reliable baseline of source quality, not heavy manual editing, token-length chunking, or hand-splitting into atomic cards** (AI handles semantic synthesis, merging, and cross-linking when compiling into `02-wiki/`):

- **External first-hand sources (web clips / articles / PDFs): mechanical cleanup only, verbatim text intact**. Strip navbars, ads, footers, empty/broken images, and malformed links, or add missing source URLs/dates, but **do not alter factual claims, numbers, dates, or quotes** (once archived in `01-raw/` and hashed, `check_evidence.py` verifies your wiki against the verbatim text). If you want bilingual translations for foreign-language articles, wrap them in `> [!translation]` callouts before archival (start with `> [!translation]` and prefix every line with `>` instead of interleaving plain paragraphs or bare blockquotes, so `check_evidence.py` strips translations cleanly).
- **Your own drafts and retrospectives (long chats / notes / reflections): let rough ideas ripen, then lightly structure or distill before ingest**. Keep short thoughts in `00-inbox/` until they form a complete argument, cover a periodic journal batch, or revise an existing wiki page (if you only want to challenge an existing claim, ask the agent directly in a query session). Unlike external sources that must stay verbatim, your own records can first be lightly organized, deduplicated, or distilled with AI (for example: *"Extract general, reusable lessons from this record and write them up as a clean, well-structured note in `00-inbox/`"*), reviewed and approved by you, and then ingested as your own original source—a cleaner source makes both ingest and verification smoother.
- **Use AI dialogue to build or deepen context (for personal ideas and drafts)**: Beyond writing solo, you can converse with AI to bring rough ideas or existing drafts to a clear, self-contained state; before saving, read through and cut any details or stances AI invented just to sound complete (leave brief gaps rather than letting AI pad them):
  - **Talk first, then capture**: When you only have a rough idea, chat with AI for a few turns to flesh out the background, triggers, or concrete examples, then have it polish the exchange into a short, lightly or partially structured note (such as brief subheadings or bullets) and save it into `00-inbox/`.
  - **Revisit existing notes in dialogue**: Share a draft already sitting in `00-inbox/` with AI and ask it to probe for omitted assumptions, details, and related context—helping you recall and enrich the original situation before reviewing and finalizing it for ingest.
- **Filter and deduplicate early to avoid compounding errors**: Unlike query-time RAG where a noisy chunk affects at most one lookup, low-quality, duplicate, or unverified sources in an LLM Wiki get compiled into multiple concept pages and keep propagating across links. Drop fluff and duplicate reposts in `00-inbox/` first, and stop low-value items with `no material` during guided ingest. By contrast, when multiple credible sources cover the same concept with new evidence, examples, or opposing views, do not hand-merge them or discard one—ingest them separately and let AI synthesize them into the same concept page in `02-wiki/` with cumulative citations and side-by-side contradiction markers.
- **Light preprocessing for three special source types**:
  - **Complex PDFs and long documents**: Convert multi-column layouts or broken tables into clean Markdown first with tools such as `markitdown`; for 100+ page documents or full books, ingest chapter by chapter to avoid dropping details in a long context.
  - **Transcripts, meeting notes, and chat logs**: Do light mechanical cleanup first (normalize speaker labels, merge broken lines, restore basic punctuation), and leave filler removal and synthesis to `ingest` (for video transcripts, see the Web Clipper template below).
  - **Sensitive internal material**: Redact secrets and personal data before archiving into `01-raw/` and locking the SHA256 hash.
- **Add context around short excerpts**: Before ingesting a standalone quote or snippet, add 2–3 sentences explaining the context and why you saved it—without altering the quoted sentence itself.
- **Read structured courses and condensed guides directly first**: For textbooks, step-by-step courses, long videos, or already tightly distilled tutorials and handbooks, reading the original end to end to digest it yourself—and then ingesting it into the wiki for review, cross-linking, and retrieval—usually works better than splitting it into atomic pages up front.

### 2. Guided Ingest

Ask your AI agent in plain language to ingest a file from `00-inbox/`.

It hashes the file to check for duplicates and runs a pre-flight check for undownloaded remote images, missing translations, or web-clipper clutter. Once cleared, it moves the file into `01-raw/`, reads the full text (plus any referenced images), and sends you a short list of key takeaways and proposed `02-wiki/` pages. **Only after you confirm or adjust the scope** does it write pages, update `index.md` and `log.md`, run `verify_wiki.py` (must be 0 FAIL) and `check_evidence.py`, and run `wiki_qmd.py sync` if QMD is installed. Finally, it lists the newly created or updated pages and reminds you to review and check them off in [review-board.base](review-board.base); an ingest wraps up once you finish that review or choose to batch-review later.

- **Prefer single-source guided ingest for best quality**: Ingesting one source at a time—confirming the takeaways and proposed page list, then reviewing the resulting pages—produces the most reliable links and evidence. Only switch to batch mode explicitly when you need to process several related sources together; even then, the agent lists candidates for you to select and runs each source sequentially through ingest, validation, and logging rather than mixing them in parallel.
- **Ingest around real questions instead of trying to empty `00-inbox/`**: Unprocessed material sitting in `00-inbox/` is fine—pull it in when a concrete question or deliverable calls for it. Bulk-ingesting without a goal piles up unread summaries and makes it hard to spot what assumptions or limits AI dropped during review.
- **Obsidian CLI vs. shell move**: When Obsidian is running with CLI enabled (**Settings → Command line interface**), the agent uses `obsidian move/rename` so Obsidian updates links automatically. If Obsidian is open without CLI enabled, the agent pauses and asks you to enable CLI, move the file inside Obsidian, or close Obsidian before falling back to shell move commands.
- **Skip word-for-word reading on routine clips**: For news, essays, and reference clips, spending 30 seconds reviewing the agent's takeaways and page plan is usually enough.
- **Let tags grow organically**: Reuse existing vault tags where possible, keep 2–4 topic tags per page, and avoid type/status words or capture labels like `clippings`. Consolidate fragmented tags during periodic lint runs.

### 3. Review Board

Every `02-wiki/` page created or edited by AI starts with `reviewed: false`. After the end-of-ingest reminder, open [review-board.base](review-board.base), read through the unreviewed pages, and check the **已核验 (Reviewed)** box (or set `reviewed: true` in frontmatter)—or leave them for a later batch review.

- **Only edited pages reset**: Ingesting an unrelated source never resets older, already-reviewed pages. An existing page returns to the unreviewed list only when `ingest`, `query`, `migrate`, or `lint` actually edits its body or frontmatter (even a path update in `sources`).

- **Do not outsource comprehension**: Let AI handle filing and linking, not your own understanding. Reviewing the board regularly reinforces what you read and surfaces prompt/style issues early so you can adjust `.agents/`.
- **Focus review on judgment calls, not line-by-line proofreading**: AI synthesis naturally flattens caveats and edge cases, so focus on fixing claims that clash with your first-hand experience, outdated details, or dropped conditions rather than polishing every sentence.

### 4. Query & On-Demand Outputs

Ask the agent to synthesize a topic, trace a timeline, or compare two mechanisms across your vault. It scans `index.md`, searches text and links, adds QMD semantic recall when its vector index is ready (or BM25 keyword search via `search` in BM25-only setups), separates vault-backed facts from outside model knowledge, appends an entry to `02-wiki/log.md`, and runs `verify_wiki.py`.

- **Revisit raw sources when a decision matters**: Routine clips can stay lossy as long as `02-wiki/` keeps the main takeaways and `sources` links searchable. For material that guides real decisions, hands-on work, or formal outputs, treat the wiki as an index map and jump back to `01-raw/` via `sources` (or QMD raw-collection search) for full nuance and boundaries.
- **Explore with Obsidian Local Graph**: Open a core concept's local graph and increase link depth to review connected ideas visually.
- **Skim `02-wiki/log.md` periodically**: The bottom entries give you a quick chronological recap of recent topics and new pages.
- **Apply the "3-month test" before writing back**: Ask yourself whether you will want to revisit or cite this answer three months from now. One-off Q&A stays in chat and `log.md`; durable comparisons or syntheses can be saved into `04-comparisons/` or `01-overview/` with your approval, and later locked as `status: archived` snapshots (whether saving a new page, editing an existing one, or archiving a snapshot, AI sets `reviewed: false` and lists the affected pages for sign-off in [review-board.base](review-board.base)).
- **How to get strong `03-outputs/` deliverables**: Once a topic matures, ask AI to compile a report, handbook, SOP, Marp deck, or Canvas map from `02-wiki/` into `03-outputs/` (use subfolders freely; files stay protected as dated snapshots by default). Because outputs draw strictly from `02-wiki/`, review the key pages first—ideally with an overview or comparison page already in place—then specify the goal, audience, format, and scope, and have AI confirm the source pages and outline before drafting.
- **Feed back only net-new insights from `03-outputs/`**: If polishing a deliverable surfaces new first-hand evidence, outside feedback, or a revision to an older claim, extract **only that new delta** into `00-inbox/` for normal ingest—do not feed entire deliverables or AI-generated summaries back into `01-raw/`, which creates circular self-citation and summaries of summaries; as long as `01-raw/` stays intact, `02-wiki/` can always be re-checked or recompiled.

### 5. Periodic Health Check (Lint)

Every ~5 ingests, the agent reminds you that a lint run may be useful, but never starts one automatically. When you ask for a lint check, it runs all three verification scripts and sorts findings into three permission tiers:

- **Tier A (auto-fixable)**: Missing or extra `index.md` rows, minor frontmatter formatting fixes, `log.md` date ordering, and mechanical style issues on `reviewed: false` pages (never touches existing SHA256 hashes in `01-raw/.manifest.json`).
- **Tier B (report only)**: Suspect numbers, dates, and quotes, evidence errors (such as broken `sources` paths), and unreferenced raw files from `check_evidence.py`, plus PDF manual-review items.
- **Tier C (approval required)**: Cross-page contradictions, knowledge gaps, fragmented tag merges, and style edits on already-reviewed pages.

If a lint run or daily browsing surfaces a page that needs to be **renamed, merged, or split**, the agent never changes page identity during ingest or lint—it runs the dedicated `migrate` workflow instead: auditing incoming links (including checking whether any read-only `01-raw/` file links to the page), proposing an exact mapping for your approval, preferring Obsidian CLI so links update cleanly (keeping merged source pages as `status: superseded` by default rather than silently deleting them), and resetting `reviewed: false` on every touched page.

### Which Workflow Handles Which Update

When maintaining `02-wiki/`, different kinds of updates belong to different workflows—pick the entry point that matches what you want to change:

- **Fold new sources or perspectives into existing pages**: run `ingest`. This is the primary entry point for growing the wiki—during ingest, the agent checks existing pages first and merges new evidence, examples, or counterpoints into matching concept and entity pages rather than only creating new ones.
- **Synthesize across pages, write comparisons, or lock a snapshot**: run `query`. Use it to compile scattered notes into an `01-overview/` summary or `04-comparisons/` page, or to finalize a mature page as `status: archived`. Before drafting a deliverable in `03-outputs/`, it usually helps to build an overview or comparison page here first as source material.
- **Change page identity or structure**: run `migrate`. Renaming a page, merging duplicates, or splitting an overgrown page is always handled as a standalone step so the agent can audit incoming links and update the index and manifest cleanly, separate from routine ingest or lint runs.
- **Clean up bookkeeping, merge fragmented tags, or add conflict markers**: run `lint`. Use it to fix index drift, formatting issues, and scattered tags, or to add contradiction callouts and outdated status markers from the health-check report.
- **Tweak wording, fix small mistakes, or add your own notes on a single page**: edit directly in Obsidian during review, then check **已核验 (Reviewed)** (`reviewed: true`) in [review-board.base](review-board.base). If QMD search is enabled, run `python3 scripts/wiki_qmd.py sync` afterward (pass `--no-embed` for BM25-only setups) so the index reflects your edits.

## Reviewing AI-Written Pages

### 3-Point Review Checklist

Scripts catch broken links and schema errors, while human judgment checks substance:

1. **Solid sourcing**: Can key claims, figures, and dates be traced via `sources` back to `01-raw/`?
2. **Clear certainty**: Are cross-source inferences (`[inferred]`) and conflicts (`[disputed]` / `> [!contradiction]`) kept distinct from direct facts (`[extracted]`)?
3. **Meaningful links**: Do inline and related links explain *why* two pages connect? If a page ends with a bare link dump, ask the agent to add brief link rationales or prune weak links.

### Review Board Views

Open [review-board.base](review-board.base) to switch between three views (labeled in Chinese by default):

- **未核验 (Unreviewed)**: Lists all pages where `reviewed == false`. Checking the box removes the page from this view.
- **含矛盾 (Contradictions / Superseded)**: Shows pages tagged with `"矛盾"` or marked `status == "superseded"`.
- **草稿/桩页 (Drafts / Stubs)**: Filters pages with `status` set to `stub` or `draft` for follow-up expansion.

> [!TIP]
> Orphan-page detection is not shown in the Bases view; check the terminal output of `python3 scripts/verify_wiki.py`.

### Inline Provenance & Status Markers

**Sentence-level provenance tags**

| Tag | Meaning | What to check |
| :-- | :-- | :-- |
| `[extracted]` | Direct fact, number, or claim from `01-raw/` | Spot-check against `sources` |
| `[inferred]` | Synthesis or inference across sources | Verify logic and avoid over-extrapolation |
| `[ambiguous]` | Unclear or incomplete in the source | Track as a follow-up research gap |
| `[disputed]` | Conflicting claims across sources | Weigh both sides yourself; AI does not adjudicate |

**Section coverage & status callouts**

- `[coverage: high]` / `[coverage: medium]` / `[coverage: low]`: Placed on H2 headings to show how well current sources cover that section.
- `> [!contradiction]`: Displays conflicting claims side by side; always paired with `"矛盾"` in `tags`.
- `> **Status: Outdated (YYYY-MM-DD)**` / `> **Status: Disputed**`: Marks superseded or contested conclusions in place without erasing history.

## Prompt Cheat Sheet

No client-specific slash commands are required. Ask naturally, and any agent that reads [AGENTS.md](AGENTS.md) will route to the right workflow.

> [!TIP]
> Automatic `AGENTS.md` loading varies across agent clients and versions (for example, Claude Code behavior depends on version, configuration, and whether a `CLAUDE.md` file is present). Confirm on first run that your agent read `AGENTS.md`. If you create a local `CLAUDE.md` shim pointing to `AGENTS.md`, add `CLAUDE.md` to `.git/info/exclude` so it stays local and untracked.

| Task | Example Prompt | What the Agent Does & Guardrails |
| :-- | :-- | :-- |
| **Single / Batch Ingest** | "Ingest the article I just put in `00-inbox/`." or "Scan `00-inbox/` and list what is worth ingesting." | Pre-checks and archives raw sources, shares takeaways and a page plan, waits for your confirmation before writing `02-wiki/` and running checks, then lists the unreviewed pages for sign-off in `review-board.base`. Low-value items can stop cleanly via `no material`. |
| **Query, Write-Back & Archive** | "Compare approach A and B using my wiki." / "Save that comparison as a wiki page." / "Archive `[[综述_xxx]]` as a snapshot." | Triggers on vault questions (not casual chat), logs to `log.md`, and runs `verify_wiki.py`. Saving a new page or setting `status: archived` always requires your approval, and any write-back or archive lists the unreviewed pages for sign-off in `review-board.base` (plain Q&A does not). |
| **Health Check (Lint)** | "Run a full lint check on my wiki." | **Manual only** (never auto-runs; suggested every ~5 ingests). Runs all three scripts, auto-fixes Tier A issues, reports Tier B suspects, and asks before touching Tier C items. |
| **Rename / Merge / Split (`migrate`)** | "Rename `[[概念_旧名]]` to `[[概念_新名]]`." or "Propose how to merge these two duplicate pages." | Isolated from ingest/lint, requires approval, checks whether `01-raw/` links to the page first, prefers Obsidian CLI for link updates, and resets `reviewed: false` on all AI-edited pages. |
| **Deliverables** | "Draft a practical handbook on topic X in `03-outputs/` based on `02-wiki/`." | Only writes to `03-outputs/` when explicitly requested, using dated snapshot filenames by default. |

> [!TIP]
> **More reliable routing in practice**: Plain language works for everyday use, but in long sessions—or when a request could look like casual chat—dropping an explicit workflow cue makes routing steadier: include "search my wiki / `query`" for vault lookups, "`output` / `03-outputs/`" for deliverables, or `ingest` / `lint` / `migrate` for explicit actions; when polishing drafts in `00-inbox/`, add "do not ingest yet" to prevent premature archival.

## Local Verification and Troubleshooting

All knowledge workflows and content synthesis are driven by your AI agent following the Markdown rules in `.agents/`. The Python code under `scripts/` stays focused on verifying that the agent followed the schema and kept tracking files intact—plus optionally improving retrieval accuracy via `wiki_qmd.py`.

All three verification scripts use Python 3.10+ standard library only and accept `--root <path>`:

```bash
# First-time setup: initialize missing local tracking files (without overwriting) and validate
python3 scripts/verify_wiki.py --init

# Structural authority: validates skeleton, frontmatter, links/embeds, SHA256 on archived
# raw files, unique filenames, aliases, index/log sync (exit code 1 on FAIL; must be 0 FAIL)
python3 scripts/verify_wiki.py

# Threshold-based candidate check: checks candidate numbers (4+ digits, decimals, commas, or
# K/M/B/% suffixes), ISO dates, and direct quotes meeting length thresholds against 01-raw/
# Report-only (skips overview/archived pages when sources is empty; accepts specific paths)
python3 scripts/check_evidence.py

# Mechanical style check against .agents/style.md (report-only; supports --include-outputs)
python3 scripts/check_style.py
```

> [!IMPORTANT]
> - `check_evidence.py` and `check_style.py` **always exit with code `0`**. Read the printed summary to see whether items need attention.
> - `check_evidence.py` is a **threshold-based candidate screener** (short plain integers and very short quotes are intentionally skipped) to help catch fabricated figures and misquotes—not a full factual proof. Structural validity and required `sources` rules are enforced by `verify_wiki.py`.

**Common Issues**

- **`verify_wiki.py` reports a `01-raw/` SHA256 mismatch**: An archived original was edited (for example, accidentally modified in Obsidian). Undo that edit to restore the original file; if the original itself contains an error, document the correction inside `02-wiki/` rather than editing `01-raw/`.
- **`verify_wiki.py` reports an unregistered file in `01-raw/`**: A file was dropped directly into `01-raw/`. Move it back to `00-inbox/` and run a normal ingest.
- **`python` opens Microsoft Store or is not found on Windows**: Use `py -3 scripts/verify_wiki.py`, or disable the `python.exe` / `python3.exe` app execution aliases in Windows Settings.
- **`verify_wiki.py --init` did not rebuild old manifest entries on a new machine**: `--init` only creates empty tracking files when missing; it never scans existing `01-raw/` files to rebuild `.manifest.json`. Copy `01-raw/.manifest.json` along with your vault when migrating machines.

## App Configuration

### Required Obsidian Settings

These three settings match the [quick setup instructions](README.md#quick-setup).

1. **Attachment folder**: **Settings → Files and links → Default location for new attachments** → `01-raw/assets/images`.
2. **Automatic link updates**: **Settings → Files and links** → enable **Automatically update internal links**.
3. **Core plugins**: **Settings → Core plugins** → enable **Bases** and **Properties view**. Page skeletons live in `.agents/templates.md`, so you can disable the core **Templates** plugin if unused.

### Recommended Obsidian Settings

1. **Enable Obsidian CLI**: **Settings → Command line interface** → enable and register the CLI so agents can use `obsidian move/rename` while Obsidian is open.
2. **Hotkey for downloading remote images**: **Settings → Hotkeys** → search **Download attachments for current file** (`editor:download-attachments`) and bind it to `Cmd+Shift+D` / `Ctrl+Shift+D`.
3. **Obsidian Sync boundaries (if used)**: Dotfolders and dotfiles are excluded by default; add `scripts/` under **Settings → Sync → Excluded folders**. Remember that **`01-raw/.manifest.json` is not synced by Obsidian Sync**—sync or back it up separately across devices.
4. **Bundled official Obsidian skills & updates**: `.agents/skills/` bundles the official skills from [`obsidianmd/obsidian-skills`](https://github.com/obsidianmd/obsidian-skills), covering [`obsidian-cli`](.agents/skills/obsidian-cli/SKILL.md), [`obsidian-bases`](.agents/skills/obsidian-bases/SKILL.md), [`obsidian-markdown`](.agents/skills/obsidian-markdown/SKILL.md), [`defuddle`](.agents/skills/defuddle/SKILL.md), [`json-canvas`](.agents/skills/json-canvas/SKILL.md), [`obsidian-headless`](.agents/skills/obsidian-headless/SKILL.md), and [`knap`](.agents/skills/knap/SKILL.md) (MIT license; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)). Sync `.agents/skills/` from upstream as Obsidian CLI, Bases, and Canvas evolve so local instructions stay current.

### Web Clipper Setup

- **Save location**: `00-inbox/` (ignored by `.gitignore` by default).
- **Keep default properties and skip manual topic tags**: Leave Web Clipper's frontmatter intact, keep `tags` empty or `clippings`, and let the AI assign consistent topic tags during ingest.
- **URL capture without switching browsers**: Send a URL directly to your agent to fetch clean Markdown into `00-inbox/` via the bundled [`defuddle`](.agents/skills/defuddle/SKILL.md) skill (install the `defuddle` CLI locally on demand; see the section above for upstream updates).

<details>
<summary>Expand: Video Subtitle Extraction Template Reference (Bilibili / YouTube)</summary>

A minimal Web Clipper reference configuration (no API keys included):

- **Shared settings**: Create a new note named `{{title}}` in `00-inbox`, vault set to last used (confirm `wiki-wiki` is active), with two properties: `source: {{url}}` and `created: {{date}}`.
- **General clip template**: No trigger; note body `{{content}}`.
- **Video transcript template**: Triggers `https://www.bilibili.com/video/` and `https://www.youtube.com/`; body uses the interpreter prompt below.
- **Interpreter settings**: Enable Interpreter and auto-run with a long-context lightweight model (default `{{fullHtml}}` context). **Privacy note: auto-run sends page context to your selected model provider—toggle it based on your privacy needs.**

Example interpreter prompt (for Chinese punctuation/paragraphs; adapt the target language as needed):

```text
{{"Extract the video transcript from this page, add accurate punctuation, and split into clear paragraphs by topic. Preserve the exact meaning and all details—do not summarize or omit anything. Output only the cleaned transcript."}}
```

</details>

<details>
<summary>Expand: Hide scripts, the Chinese guide, the README.en.md redirect, and license files in the file explorer (no plugins)</summary>

This CSS hides `scripts/` and four files at the vault root in the file explorer only. Search, links, and sync settings stay unchanged. To keep the files in sync, retain their names and sync scope. The extensionless `LICENSE` file requires **Settings → Sync → Sync all other types**.

Open the snippets folder under **Settings → Appearance → CSS snippets**. Create or update `hide-scripts.css` with the CSS below, save it, reload the list, and enable the snippet. Toggle it off to see the files again.

```css
.tree-item:has(> .nav-folder-title[data-path="scripts"]),
.nav-folder:has(> .nav-folder-title[data-path="scripts"]),
.tree-item:has(> .nav-file-title[data-path="README.en.md"]),
.tree-item:has(> .nav-file-title[data-path="user-guide.md"]),
.tree-item:has(> .nav-file-title[data-path="LICENSE"]),
.tree-item:has(> .nav-file-title[data-path="THIRD_PARTY_NOTICES.md"]) {
  display: none !important;
}
```

To also hide `scripts/` from search and the graph, add it under **Settings → Files and links → Excluded files**. This also lowers its ranking in the quick switcher and link suggestions.

</details>

## Optional Enhancements

### Galaxy View (3D Graph)

For a lightweight 3D vault overview, install the community plugin **Galaxy View** (ID: `galaxy-view`, repo: [Longwind1984/galaxy-view](https://github.com/Longwind1984/galaxy-view)) from **Settings → Community plugins**, or via Obsidian CLI: `obsidian plugin:install id=galaxy-view enable`.

You can bind `Cmd+G` / `Ctrl+G` to `galaxy-view:open` while keeping the built-in Local Graph (`graph:open-local`) for topic review. Filter out `00-inbox`, `01-raw`, `03-outputs`, and root files to focus on `02-wiki/`.

Reference color groups (compatible with `.obsidian/graph.json` `colorGroups`):

| Rule / Page Type | Query | Color |
| :-- | :-- | :-- |
| Contradictions / Disputes | `tag:#矛盾` | Red `#ef4444` |
| `overview` | `path:"02-wiki/01-overview/"` | Pink `#ec4899` |
| `concept` | `path:"02-wiki/02-concepts/"` | Purple `#8b5cf6` |
| `entity` | `path:"02-wiki/03-entities/"` | Green `#10b981` |
| `comparison` | `path:"02-wiki/04-comparisons/"` | Amber `#f59e0b` |
| `source` | `path:"02-wiki/05-sources/"` | Blue `#3b82f6` |

### Built-In Canvas Boards

No third-party plugin is needed. Ask your agent to generate a `.canvas` topic map in `03-outputs/` using the bundled [`json-canvas`](.agents/skills/json-canvas/SKILL.md) skill from [`obsidianmd/obsidian-skills`](https://github.com/obsidianmd/obsidian-skills) (sync from upstream as noted above).

### QMD Local Semantic Search

Once your wiki grows large enough that `index.md` and keyword search miss paraphrased concepts, you can optionally enable project-isolated `@tobilu/qmd@2.9.0` for **offline multilingual semantic search**. Leaving it uninstalled has zero impact—workflows automatically log `[qmd:skip]` and continue.

- **Environment & platform scope**: Requires **Node.js ≥ 22** (Node 22 / 24 LTS recommended) and `npm`. All dependencies, SQLite indices, config, and GGUF models stay isolated inside `.qmd/`. Vector search supports macOS (x64 / arm64), Linux, and Windows **x64** (upstream `sqlite-vec@0.1.9` does not ship Windows ARM64 prebuilts); the repo must live on a local disk (no UNC network paths). CI validates QMD setup, indexing, and BM25 search on Linux and Windows (with macOS verified locally) without downloading GGUF models, so full local vector inference depends on your local machine.
- **Downloads & BM25-only boundary**: `setup` downloads three GGUF models from Hugging Face (~**3 GB** total including dependencies). To try sub-second BM25 keyword search without downloading models, run `python3 scripts/wiki_qmd.py setup --skip-pull --skip-embed`—note that this is a **per-command setup flag**, not a persistent no-model mode, so subsequent BM25-only syncs should run `python3 scripts/wiki_qmd.py sync --no-embed`. On CPU-only machines, `vsearch` cold start takes roughly **50–60 seconds** while loading models.
- **Default search scope**: No background daemon required. Searches the `wiki` collection by default (`index.md` and `log.md` excluded). Pass `-c raw` to search archived `01-raw/YYYY/MM/*.md`, `01-raw/YYYY/*.md`, and legacy top-level `01-raw/*.md` files (PDFs are not indexed; `01-raw/assets/` and invalid subfolders are excluded), or `-c all` for both. After upgrading an existing vault with `.qmd/`, run `python3 scripts/wiki_qmd.py sync` (or `sync --no-embed` for BM25-only) once if `stale_config` is reported.

```bash
# 1. Install isolated QMD and build vector index
python3 scripts/wiki_qmd.py setup

# 2. Check readiness, document count, and pending embeddings (supports --json)
python3 scripts/wiki_qmd.py status

# 3. Incrementally sync index & vectors (skips cleanly if uninstalled; pass --no-embed for BM25-only)
python3 scripts/wiki_qmd.py sync

# 4. Semantic vector search (defaults to wiki; add -c raw or -c all as needed)
python3 scripts/wiki_qmd.py vsearch "how a persistent wiki compounds insights"

# 5. Hybrid rerank query (on demand) and fast BM25 keyword search
python3 scripts/wiki_qmd.py query "difference between persistent wiki and query-time retrieval"
python3 scripts/wiki_qmd.py search "LLM Wiki"
```

<details>
<summary>Expand: Uninstall Local QMD (frees ~3 GB without touching 01-raw/ or 02-wiki/)</summary>

Removing `.qmd/` deletes only local QMD packages, models, indices, and config. Your raw files and wiki notes remain untouched; re-run `setup` anytime to restore it.

macOS / Linux:

```bash
rm -rf .qmd
```

Windows PowerShell:

```powershell
Remove-Item -LiteralPath '.qmd' -Recurse -Force
```

</details>

<details>
<summary>Expand: QMD Sync Boundaries & Troubleshooting</summary>

- **When to run `sync` manually**: Ingest, migrate, and query write-backs trigger `sync` automatically. After lint runs, archiving pages, or direct manual edits in Obsidian, `status` showing `ready` does not guarantee the index reflects your newest file edits—run `python3 scripts/wiki_qmd.py sync` (or `sync --no-embed` in BM25-only use).
- **Missing vectors vs. missing models**: If no vectors exist yet (e.g., after `--skip-embed`), `vsearch` / `query` will fail the pre-check and ask you to run `setup` or `sync` (`--allow-download` does not bypass the missing-vector check). When vectors exist but a local `.gguf` model file is missing, re-run with `--allow-download`, or inspect `missing_vsearch_models` / `missing_query_models` via `python3 scripts/wiki_qmd.py status --json`.
- **Native module build failures (macOS / Windows)**: If `better-sqlite3` lacks a prebuilt binary, install Xcode Command Line Tools (`xcode-select --install`) on macOS. On Windows x64, switch to Node 22 / 24 LTS first for prebuilt binaries, and install Visual Studio C++ Build Tools only if native compilation fails.

</details>

### IDE Folder Icons

<details>
<summary>Expand: VS Code / AI IDE Folder Icons (Material Icon Theme)</summary>

Install **Material Icon Theme** (`PKief.material-icon-theme`) and add the following to `.vscode/settings.json` (already ignored by `.gitignore`):

```json
{
  "workbench.iconTheme": "material-icon-theme",
  "material-icon-theme.folders.associations": {
    "00-inbox": "download",
    "01-raw": "archive",
    "02-wiki": "docs",
    "03-outputs": "export",
    "01-overview": "home",
    "02-concepts": "review",
    "03-entities": "class",
    "04-comparisons": "delta",
    "05-sources": "resource",
    "handbook": "lib",
    ".qmd": "database"
  }
}
```

</details>

## Appendix

### Where to Customize Agent Rules

AI agents must never edit framework rules or scripts during routine wiki maintenance. To customize behavior yourself, edit:

- **Workflow steps & confirmation gates** → `.agents/workflows/` (`ingest.md`, `query.md`, `lint.md`, `migrate.md`, `outputs.md`)
- **Five page skeletons** → `.agents/templates.md`
- **Markdown style rules** → `.agents/style.md`
- **Global routing & core guardrails** → [AGENTS.md](AGENTS.md)
- **Schema enums & regexes** → `scripts/wiki_common.py` (single source of truth across scripts)

### Migrating from a Legacy Vault

<details>
<summary>Expand: Safe Migration from a Legacy Vault (Unnumbered Folders or Early Tracked Clones)</summary>

If you have an older unnumbered-folder vault (`inbox / raw / wiki / outputs`) or an early numbered clone where personal knowledge files were once tracked by Git, **do not run `git pull` directly inside the old vault**—pulling skeleton-isolation commits can delete previously tracked files from your working tree. Follow these five steps and keep your old vault until verification passes:

1. **Back up the entire old vault**: Copy the full folder to a safe backup location, including hidden tracking files (`raw/.manifest.json` / `01-raw/.manifest.json`), image attachments, and untracked notes.
2. **Clone the current framework into a fresh folder**: Run `python3 scripts/verify_wiki.py --init` to confirm the clean skeleton passes.
3. **Copy content and convert tracking files (preserving originals, SHA256 hashes, and log order)**:
   - Early numbered clone: copy `00-inbox/`, `01-raw/` (including `.manifest.json` and `assets/images/`), `02-wiki/` (including `index.md` and `log.md`), and `03-outputs/` from the backup into the same folders as-is, and skip the `raw/` → `01-raw/` prefix conversions below. The remaining items apply to unnumbered vaults only:
   - Old `inbox/` → `00-inbox/`; old `outputs/` → `03-outputs/`;
   - Manifest-registered originals and `assets/images/` from old `raw/` → `01-raw/` (keep original file contents untouched; put unregistered files in `00-inbox/` to ingest normally);
   - Pages from old `wiki/` → the matching `02-wiki/{01-overview,02-concepts,03-entities,04-comparisons,05-sources}/` subfolders, updating `sources:` prefixes in frontmatter from `raw/` to `01-raw/`;
   - Migrate `01-raw/.manifest.json`: update `source_path` prefixes from `raw/` to `01-raw/` and update `pages_created` / `pages_updated` paths from `wiki/` to `02-wiki/{01-overview,02-concepts,03-entities,04-comparisons,05-sources}/` while preserving existing SHA256 hashes;
   - Migrate `02-wiki/log.md`: keep chronological order and update every raw path prefix (in `- Raw:` lines, `ingest` headings, and after `no material:`) from `raw/` to `01-raw/`;
   - Migrate `02-wiki/index.md`: reorder the five H2 sections and their entries to match the required order (`## 综述`, `## 概念`, `## 实体`, `## 比较`, `## 来源`).
4. **Update app settings**: Point Obsidian's attachment folder to `01-raw/assets/images`, Web Clipper to `00-inbox`, and update any Graph / Galaxy View `path:` filters.
5. **Verify and rebuild QMD**: Run `python3 scripts/verify_wiki.py` until `fail=0`, then confirm the archived `01-raw/` file count matches the manifest entry count and the total page count across the five wiki subfolders matches the old vault (an empty skeleton also passes with `fail=0`, so passing verification alone does not confirm all content was migrated); if using QMD, run `python3 scripts/wiki_qmd.py setup` in the new vault. Only remove the old backup after verifying everything.

</details>

### Design Origins and Reference Repositories

Starting from Andrej Karpathy's [LLM Wiki gist](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f), this project draws on and adapts ideas from three community repositories:

- **[josephmqiu/karpathy-llm-wiki-template](https://github.com/josephmqiu/karpathy-llm-wiki-template)**: Inspired the lean root entrypoint + workflow routing split, `01-raw/.manifest.json`, isolated `migrate` workflow, and MOC overviews. Replaced its large Bash validator, `kill-switch`/`autoresearch`, and tool-specific hooks with zero-dependency Python (`scripts/wiki_common.py` SSOT) and client-agnostic `AGENTS.md` + `.agents/`.
- **[shannhk/llm-wikid](https://github.com/shannhk/llm-wikid)**: Inspired the human review gate (`reviewed: false`), per-type page templates, and centralized review board. Dropped Templater syntax and unofficial `file.frontmatter.*` expressions in favor of AI-facing `.agents/templates.md` and an official `obsidian-bases` `review-board.base`.
- **[Astro-Han/karpathy-llm-wiki](https://github.com/Astro-Han/karpathy-llm-wiki)**: Adapted the mechanical evidence checker `check_evidence.py` (original copyright and MIT License in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)) along with locate-before-writing discipline, sentence provenance & section coverage tags, `Status: Outdated / Disputed` preservation, `no material` short-circuiting, and single-source closing rules. Extended `check_evidence.py` for YAML `sources:`, frontmatter/translation/wikilink stripping, Chinese quotation marks & length thresholds, and PDF manual-review routing.
