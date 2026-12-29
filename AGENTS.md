# LLM Wiki 仓库操作规范（AGENTS.md）

本文件供本地 AI Agent 使用。执行知识任务前按 §5 读取对应工作流。字段枚举与格式正则以 `scripts/wiki_common.py` 为唯一来源。

## 1. 仓库定位与职责

这是一个基于 Obsidian 和本地 AI Agent 的个人 Markdown 知识库框架。

`00-inbox/` 收集资料 → `01-raw/` 归档原文 → `02-wiki/` 整理知识 → `03-outputs/` 按需交付。

AI 负责归档、整理、关联、溯源与校验。用户负责选源、提问、确认与人工核验。

## 2. 目录与读写权限

| 位置 | AI 操作范围 |
| --- | --- |
| `00-inbox/` | 零门槛收录新稿。入库前经用户确认按素材处理：外部原稿仅做无损清洗、补元数据和对照译文，不改原意、数字、日期与引文；个人草稿与复盘可轻度结构化、去重或提炼，由本人核对定稿。入库时移至 `01-raw/`。 |
| `01-raw/` | 仅可新增归档原稿（默认按 `YYYY/MM/YYYY-MM-DD-slug.md` 或 `.pdf` 时间分桶，兼容 `YYYY/` 与历史顶层平铺）和图片附件，更新 `.manifest.json`。 |
| `02-wiki/` | 按工作流维护五类内容页、`index.md` 和 `log.md`。 |
| `review-board.base` | 按需维护人工核验看板的视图与筛选公式。 |
| `03-outputs/` | 仅按明确要求生成成品，默认保护历史快照。成品不参与知识页校验。 |
| `AGENTS.md`、`.agents/`、`scripts/` | 日常知识维护时只读，框架维护另行处理。 |
| `.obsidian/` | Obsidian 运行时禁止直接改写配置，界面设置由用户操作。 |
| `.qmd/` | 项目独立的可选索引与模型缓存，仅通过 `scripts/wiki_qmd.py` 维护，不入 Git。 |

## 3. 核心操作约束

1. **原文只读**。`01-raw/` 归档原稿（默认按 `YYYY/MM/` 时间分桶，兼容 `YYYY/` 与历史顶层平铺）归档即登记 SHA256，归档后永不修改，不得跨桶或移回顶层。严禁主题子目录（含 `references` 等）、非法月份、更深嵌套及符号链接；原稿文件名须全局唯一（不区分大小写）。校验时重算哈希，`01-raw/assets/images/` 附件不参与逐文件哈希校验。勘误写入 `02-wiki/`。
2. **人工核验**。AI 新建或修改的知识内容页（不含 `index.md`、`log.md`）必须设 `reviewed: false`，并更新 `updated` 日期。仅用户人工核验后可设为 `true`。入库收尾时须向用户列出本次待核验页面清单，提示前往 `review-board.base` 审阅打勾（待用户核验确认或明确延后集中审阅才算结束）。
3. **先核对证据**。精确数字、日期、直接引文先在对应原文定位。引文保留原语种，译文放在引号外的括号中。配图先看再写。写入后对相关页面运行 `check_evidence.py`。
4. **保留分歧**。冲突用 `> [!contradiction]` 标注，`tags` 同步加入 `"矛盾"`，两者必须同时出现或同时缺省。保留旧结论，用 `> **Status: Outdated (YYYY-MM-DD)**` 或 `> **Status: Disputed**` 标明状态。事实与观点争议只列清单，等用户确认后处理。
5. **单独迁移**。改名、合并、拆分知识页须先提案并获确认，单独走 `migrate`，禁止在入库或体检中顺手操作。入库和迁移的文件移动规则见 §7。
6. **本地记账**。四个知识目录内的个人内容及账本默认由 `.gitignore` 忽略。知识任务不提交 Git，严禁用 `git add -f` 强制纳入个人资料。框架规则、脚本或根文档按需提交，推送前核对 `git status`。每次知识工作流收尾时须追加 `02-wiki/log.md`，再运行 `verify_wiki.py` 至 0 FAIL，按 §6 同步索引。
7. **写入前确认**。入库先查重，新稿预检后再归档，已归档资料复用原稿。逐篇报告核心要点与拟改页面清单，获得确认后才写 `02-wiki/`。范围不清或改动较大时先提案，获准后再写盘。

## 4. 知识页 Schema 与正文约定

```yaml
---
title: "概念_费曼学习法"
type: concept              # overview | concept | entity | comparison | source
summary: "一句话核心摘要"
tags: ["学习方法", "费曼技巧"]
aliases: []                # 可为空；不得与他页文件名或他页别名冲突
status: draft              # stub | draft | stable | archived | superseded
reviewed: false            # 布尔值；AI 写入一律 false
sources: ["01-raw/2026/12/2026-12-23-example.md"]  # 01-raw/ 相对路径（默认 YYYY/MM/ 分桶，兼容 YYYY/ 与历史顶层）；仅 overview 允许 []
related: ["[[概念_示例]]"]  # 可选；YAML 中双链必须加引号
created: 2026-12-23
updated: 2026-12-23
---
```

- `source_url` 为可选字符串，仅 `type: source` 页可用。
- `type` 与目录必须一一对应（`overview → 01-overview/`、`concept → 02-concepts/`、`entity → 03-entities/`、`comparison → 04-comparisons/`、`source → 05-sources/`）。
- `title` 建议与文件名一致（不一致触发 WARN）。`created` 和 `updated` 使用合法的 `YYYY-MM-DD` 日期。
- 正文按句标注 `[extracted]` / `[inferred]` / `[ambiguous]` / `[disputed]`，按章节标注 `[coverage: high|medium|low]`。矛盾标记见 §3.4，排版见 `.agents/style.md`。
- 每页用 2–4 个主题标签，优先复用已有标签，不设白名单。用短词或最多两层 `领域/子主题`，不照搬剪藏标签，不用页面类型、状态或 `clippings`。体检时提议合并同义或零散标签。

## 5. 工作流路由与触发范围

首次克隆按 `README.md` 初始化。已有归档原文却缺少 `.manifest.json` 时，先恢复原账本，不能用 `--init` 生成的空清单替代历史记录。

闲聊、仓库配置、脚本开发和框架文档维护不触发知识工作流，不记入知识日志。

| 用户意图 | 执行前读取 |
| --- | --- |
| 收录网页、入库剪藏或 PDF、消化已归档资料 | `.agents/workflows/ingest.md` |
| 库内提问、检索、对比、沉淀回答或定稿归档 | `.agents/workflows/query.md` |
| 明确要求体检（每累计 5 次入库只提醒，不自动跑） | `.agents/workflows/lint.md` |
| 改名、合并、拆分或处理重复页 | `.agents/workflows/migrate.md` |
| 明确要求交付手册、SOP、报告、Marp 演示文稿或 Canvas 白板 | `.agents/workflows/outputs.md` |
| 新建或补全知识页 | 另读 `.agents/templates.md` 中对应 `type` 的骨架 |
| 询问本仓库用法、配置、排障或规则（不触发知识工作流、不记日志） | 按需读 `user-guide.md`（英文读 `user-guide.en.md`）与 `README.md` 直接作答并附章节位置；核实具体步骤或脚本行为以 `.agents/` 与 `scripts/` 为准 |

## 6. 校验与检索命令

核心校验使用 Python 3.10+ 标准库。下文与工作流中的 `python3` 在 Windows 上换用 `python` 或 `py -3`。按当前 Shell 执行命令，仓库内记录的相对路径统一用 `/`。

- `python3 scripts/verify_wiki.py [--init]` 判定全库结构与账本是否合规。首次克隆加 `--init` 补齐空账本，不覆盖已有文件。有 FAIL 退出 1，仅 WARN 或全部通过退出 0。
- `python3 scripts/check_evidence.py [页面…]` 按阈值筛查数字、日期和引文，PDF 需人工核对。
- `python3 scripts/check_style.py [页面…]` 检查机械排版，可加 `--include-outputs`。
- `python3 scripts/wiki_qmd.py <setup|sync|search|vsearch|query|status>` 默认搜 `wiki`，`-c raw` 搜归档 Markdown（含 `YYYY/MM/`、`YYYY/` 分桶及历史顶层，不含 PDF），`-c all` 搜两者。

证据与排版脚本只报告、不改文件，退出码恒为 0，须阅读报告。

入库、迁移或将查询结果沉淀为新页时，记账且校验通过后运行 `python3 scripts/wiki_qmd.py sync`。仅用 BM25 时加 `--no-embed`。未安装时自动跳过，同步失败须明确告警并给出恢复命令，不回滚已写内容。

## 7. 可选工具与能力

`.agents/skills/` 收录了来自官方仓库 [`obsidianmd/obsidian-skills`](https://github.com/obsidianmd/obsidian-skills)（MIT 许可）的 Obsidian 技能集。建议随 Obsidian 升级定期从上游同步更新；涉及外部命令行工具的能力仍需本机安装，使用前先检查可用性。

| 能力 | 优先使用 | 不可用时 |
| --- | --- | --- |
| 双链、标签、属性查询 | [`obsidian-cli`](.agents/skills/obsidian-cli/SKILL.md) | 本地全文检索 |
| 看板维护 | [`obsidian-bases`](.agents/skills/obsidian-bases/SKILL.md) | 参考现有看板与官方语法 |
| Markdown 编写 | [`obsidian-markdown`](.agents/skills/obsidian-markdown/SKILL.md) | 遵循仓库模板与排版规范 |
| 网页抓取 | [`defuddle`](.agents/skills/defuddle/SKILL.md) | 提示使用 Web Clipper 或提供原文 |
| Canvas 生成 | [`json-canvas`](.agents/skills/json-canvas/SKILL.md) | 说明缺少该技能 |

入库和迁移时优先用 `obsidian move` 或 `obsidian rename`。Obsidian 运行中且 CLI 不可用时暂停，提示用户启用 CLI、在应用内手动移动或关闭应用。仅在 Obsidian 未运行时可用系统命令移动，随后立即运行 `verify_wiki.py`。

## 8. 命名、链接与记账约定

正文与文件名可按用户语言书写。索引标题、矛盾标签及日志格式等[固定字面量](user-guide.en.md#required-runtime-literals)不得翻译。

- **命名**：中文建议用下划线（如 `概念_费曼学习法`），不限定前缀。`02-wiki/` 下文件名全库唯一，扩展名统一小写 `.md`。避免 Windows 禁用字符（`< > : " / \ | ? *`）、尾随空格或句点及系统保留名。内容页文件名不得为 `index` 或 `log`（看板按文件名排除这两个名字）。
- **链接与嵌入**：站内链接一律用 `[[文件名]]` 或 `[[文件名|显示名]]`（表格内管道符转义为 `[[文件名\|显示名]]`），**严禁裸写 `[[别名]]`**（别名仅用于 Obsidian 搜索补全）；嵌入图片或 PDF 用 `![[文件名.png]]`、`![[文件名.png|300]]`、`![[论文.pdf#page=3]]`。
- **索引 `02-wiki/index.md`**：固定五个二级标题 `## 综述`、`## 概念`、`## 实体`、`## 比较`、`## 来源`，每行 `- [[文件名]] — summary`。
- **日志 `02-wiki/log.md`**：最旧在上、追加到底部，标题行统一 `## [YYYY-MM-DD] <ingest|query|lint|migrate|output> | <摘要>`；入库记 `- Raw: 01-raw/<相对路径>`（默认如 `01-raw/2026/12/2026-12-23-example.md`，兼容历史顶层 `01-raw/2026-12-23-example.md`），无干货记 `## [YYYY-MM-DD] ingest | no material: 01-raw/<相对路径>`。
