# LLM Wiki 仓库操作规范（AGENTS.md）

> 跨 Antigravity / Codex / Cursor 通用的常驻规则入口。具体步骤按路由表先读 `.agents/workflows/*.md` 与 `.agents/templates.md`；字段枚举与格式正则以 `scripts/wiki_common.py` 为唯一来源。

---

## 1. 这是什么仓库

本仓库是泛领域持久化 LLM Wiki 知识库，采用四段流水线 **`00-inbox/` → `01-raw/` → `02-wiki/` → `03-outputs/`**。
AI 负责把原始资料编译并持续维护到结构化复利层 `02-wiki/`；人类负责选源、提问、跟读确认与人工核验。
所有操作强调可追溯、强约束、单源记账闭环，不依赖特定 IDE 或 CLI 的私有钩子。仓库默认通过 `.gitignore` 忽略四个知识目录中的个人内容与本地账本（公开仓库仅跟踪目录骨架、规则、脚本与文档）；请勿强制提交个人文件，推送前仍应核对 `git status`。

---

## 2. 目录与读写权限

| 目录 / 文件 | 职责 | AI 读写权限 |
| --- | --- | --- |
| `00-inbox/` | Web Clipper 默认落点与待处理 PDF（普通文件被 `.gitignore` 忽略） | 仅入库时移出到 `01-raw/` |
| `01-raw/` | 原始资料归档层（`YYYY-MM-DD-slug.md/.pdf`、`01-raw/assets/images/`、`.manifest.json`；仅 `.gitkeep` 入 Git） | **严格只读**（仅归档新建与更新 manifest） |
| `02-wiki/` | 结构化知识层（`01-overview` / `02-concepts` / `03-entities` / `04-comparisons` / `05-sources` + `index.md` + `log.md`；仅 `.gitkeep` 入 Git） | 可按工作流新建与维护 |
| `review-board.base` | Obsidian Bases 人工核验看板（根目录，筛选 `02-wiki/` 内容页） | 按需维护视图与筛选公式 |
| `03-outputs/` | 按需交付成品（手册、SOP、报告、Marp 演示文稿、Canvas 白板；不走 `verify_wiki.py`；仅 `.gitkeep` 入 Git） | 仅用户明确要求时新建（默认快照保护） |
| `.agents/` | 五份工作流细则（`workflows/`）、五类页面结构骨架（`templates.md`）与排版规范（`style.md`） | 只读参考，日常知识维护严禁修改 |
| `scripts/` | 校验与可选检索脚本 | 日常知识维护严禁修改 |
| `.qmd/` | 可选项目隔离 QMD 语义索引与本地模型缓存（被 `.gitignore` 忽略、Obsidian 隐藏） | 仅通过 `scripts/wiki_qmd.py` 维护，不入 Git |

---

## 3. 七条铁律

1. **`01-raw/` 严格只读**：顶层 `01-raw/*.md` 与 `01-raw/*.pdf` 原文一旦归档即登记 SHA256，永不修改（`verify_wiki.py` 会重算 SHA256 检测篡改；`01-raw/assets/images/` 图片附件单独归档，不纳入逐文件哈希校验）；需要纠错时写更正页或在 `02-wiki/` 标注，不改原稿。
2. **人工核验门禁**：AI 新建或更新的任意 `02-wiki/` 页面，Frontmatter 的 `reviewed` **必须为 `false`**；仅人工审阅后在 Obsidian 改为 `true`。
3. **先定位再动笔**：精确数字、日期、直接引文必须先在对应 `01-raw/` 原文中找到再写入，直接引文保持原语种（译文放引号外括号）；配套图片先看再写；落盘后跑 `check_evidence.py`。
4. **事实与观点矛盾不自动改写**：发现冲突必须用 `> [!contradiction]` 标注并在 `tags` 加入 `"矛盾"`；旧结论不删除，改用 `> **Status: Outdated (YYYY-MM-DD)**` 或 `> **Status: Disputed**` 保留脉络；事实/观点类争议只出清单待人工确认。
5. **页面身份变更隔离**：改名、合并、拆分一律单独走 `.agents/workflows/migrate.md`（先提议等确认，优先用 `obsidian rename/move`；若 Obsidian 正在运行但未开启 CLI，先提示用户启用 CLI、在 Obsidian 内手动移动或关闭 Obsidian 后再继续；仅当 Obsidian 未运行时才用当前 Shell 对应的移动命令——Bash/Zsh 用 `mv`、PowerShell 用 `Move-Item`、CMD 用 `move`——并立即跑 `verify_wiki.py`）；严禁在日常 ingest 或 lint 中顺手改名或合并。
6. **默认忽略边界 + 单源记账闭环**：`00-inbox/`、`01-raw/`、`02-wiki/`、`03-outputs/` 内的个人内容与本地账本（`.manifest.json`、`index.md`、`log.md`）默认由 `.gitignore` 忽略，**严禁 `git add -f` 将个人知识推送到公开远程仓库**（推送前仍应检查 `git status`）。每次 `ingest` / `query` / `lint` / `migrate` / `output` 不执行知识页 Git 提交，统一以 **`02-wiki/log.md` 追加记账 + `verify_wiki.py` 0 FAIL + 可选 `wiki_qmd.py sync`** 作为原子收尾（仅修改框架规则、脚本或根文档时按需提交 Git）。
7. **拿不准先提议再动手**：单篇入库必经「核心要点 + 拟改页面清单」用户确认；涉及边界模糊或大规模改动时先提议，获准后再写盘。

---

## 4. `02-wiki/` 页面 Frontmatter 与正文约定

```yaml
---
title: "概念_费曼学习法"
type: concept              # overview | concept | entity | comparison | source
summary: "一句话核心摘要"
tags: ["学习方法", "费曼技巧"]
aliases: []                # 可为空；不得与他页文件名或他页别名冲突
status: draft              # stub | draft | stable | archived | superseded
reviewed: false            # 布尔值；AI 写入一律 false
sources: ["01-raw/2026-12-23-example.md"]  # 01-raw/ 顶层相对路径；仅 overview 允许 []
related: ["[[概念_示例]]"]  # 可选；YAML 中双链必须加引号
created: 2026-12-23
updated: 2026-12-23
---
```

- `source_url` 为可选字符串字段，**仅 `type: source` 页允许出现**（在 `concept` 等其他类型页中填写会被 `verify_wiki.py` 拒绝）。

- `type` 必须与所在子目录严格对应：`overview → 01-overview/`、`concept → 02-concepts/`、`entity → 03-entities/`、`comparison → 04-comparisons/`、`source → 05-sources/`。
- `title` 建议与文件名一致（不一致触发 WARN）；`created` / `updated` 为合法 `YYYY-MM-DD`。
- 正文采用句级来源标签 `[extracted]` / `[inferred]` / `[ambiguous]` / `[disputed]` 与章节覆盖度 `[coverage: high|medium|low]`；凡出现 `> [!contradiction]` 必须在 `tags` 同步包含 `"矛盾"`（双向一致）。
- `tags` 遵循「自然生长 + 轻护栏 + `lint` 定期剪枝」：不设封闭白名单，入库前优先复用库内已有标签避免同义词分裂；每页仅打 2–4 个主题标签（不打页面类型、状态或 `clippings` 等采集词，不照搬 `01-raw/` 剪藏标签），风格保持统一（扁平短词或最多两层 `领域/子主题`），并在 `lint` 时定期提议合并碎标签。
- 正文结构与排版见 `.agents/style.md`。

---

## 5. 工作流与模板路由表

| 用户意图 / 触发场景 | 动手前先读 |
| --- | --- |
| 入库 `00-inbox/` 剪藏或 PDF、消化 `01-raw/` 素材、抓取网页入库 | `.agents/workflows/ingest.md` |
| 基于知识库提问、检索、对比分析、沉淀回答或定稿归档 | `.agents/workflows/query.md` |
| 做一次知识库体检 / lint（每累计 5 次 ingest 主动提醒，不自动跑） | `.agents/workflows/lint.md` |
| 改名、合并、拆分已有页面或处理重复页 | `.agents/workflows/migrate.md` |
| 明确要求生成手册 / SOP / 专题报告 / Marp 演示文稿 / Canvas 白板 | `.agents/workflows/outputs.md` |
| 新建综述 / 概念 / 实体 / 比较 / 来源页 | `.agents/templates.md`（按 `type` 取对应骨架） |

---

## 6. 校验与可选检索命令

> **跨平台命令约定**：下文及 `.agents/workflows/` 中的 `python3` 表示 Python 3.10+ 解释器（macOS / Linux 用 `python3`，Windows 用 `python` 或 `py -3`）；Shell 命令按当前终端语法执行；写入 Frontmatter、manifest、日志与双链的仓库相对路径一律使用正斜杠 `/`。

- `python3 scripts/verify_wiki.py [--init]`：结构合法性的最终判定入口；校验目录骨架、YAML Frontmatter、死链与嵌入、manifest 与顶层原稿 SHA256、`log.md` 对账与时序、`index.md` 双向对账、孤立页、文件名全库唯一（`unique-names`）、桩页腐烂、别名冲突、矛盾标签一致与 `00-inbox/` 待处理数。首次克隆传 `--init` 可在不覆盖已有文件的前提下自动初始化本地空账本（`.manifest.json`、`index.md`、`log.md`）。有 FAIL 退出码 1（收尾前必须 0 FAIL）；仅 WARN 退出码 0。
- `python3 scripts/check_evidence.py [页面…]`：按候选项阈值（长数字/带小数或单位的数字、ISO 日期、达标长度的直接引文）核查正文内容是否存在于 `sources` 指向的 `01-raw/` 原文，并单列 PDF 人工核查项与未引用原文；对空 `sources` 的 `overview` 或 `status: archived` 页跳过校验（结构合法性仍以 `verify_wiki.py` 为准）。只报告不改文件，退出码恒 0。
- `python3 scripts/check_style.py [页面…]`：对照 `.agents/style.md` 核查纯机械 Markdown 排版项（空行、标题层级/长度、分隔线、代码块语言、表格列对齐、Tab 缩进与嵌套深度、多行引用硬换行与 `#小节` 锚点），自动跳过豁免文件并按 `reviewed` 状态分桶。只报告不改文件，退出码恒 0（传 `--include-outputs` 或具体路径可额外核查 `03-outputs/`）。
- `python3 scripts/wiki_qmd.py <setup|sync|search|vsearch|query|status>`：可选项目隔离 QMD 本地语义检索入口（完全隔离在 `.qmd/`，不触碰宿主 `~/.config/qmd` 与 `~/.cache/qmd`）。检索默认仅查 `wiki` 集合（对应 `02-wiki/`），`-c raw`（仅索引顶层 `01-raw/*.md`，不含 PDF）/ `-c all` 显式回溯原文；未安装 `.qmd/` 时 `sync` 自动输出 `[qmd:skip]` 并以退出码 `0` 跳过；工作流中 `sync` 一律在 `verify_wiki.py` 通过且记账完成后执行，失败响亮告警但绝不回滚已落盘内容。

---

## 7. 可用官方工具（全局 Obsidian 插件技能）

以下技能由已安装的全局 **Obsidian** 插件提供，按需直接调用对应 skill：

| 能力 | 技能名 | 用途 |
| --- | --- | --- |
| Vault 查询与改名 | `obsidian-cli` | 查双链/反链、标签、属性；执行 `obsidian rename/move` |
| 审核看板语法 | `obsidian-bases` | 维护 `review-board.base` 视图与筛选公式 |
| Obsidian 语法 | `obsidian-markdown` | 规范编写 wikilink、callout、嵌入与属性 |
| 网页抓取 | `defuddle` | 抓取网页为干净 Markdown 落到 `00-inbox/`（Web Clipper 补充） |
| 主题画布 | `json-canvas` | 按需生成 `.canvas` 主题关系图 |

---

## 8. 命名、链接与记账约定

- **命名**：建议「中文 + 下划线」（如 `概念_费曼学习法`、`人物_马斯克`），不设封闭前缀白名单；硬约束为 `02-wiki/` 下文件名全库唯一、知识页扩展名统一小写 `.md`，且避免 Windows 禁用文件名字符（`< > : " / \ | ? *`）、尾随空格或句点及系统保留名。
- **链接与嵌入**：站内链接一律用 `[[文件名]]` 或 `[[文件名|显示名]]`（表格内管道符转义为 `[[文件名\|显示名]]`），**严禁裸写 `[[别名]]`**（别名仅用于 Obsidian 搜索补全）；嵌入图片或 PDF 用 `![[文件名.png]]`、`![[文件名.png|300]]`、`![[论文.pdf#page=3]]`。
- **索引 `02-wiki/index.md`**：固定五个二级标题 `## 综述`、`## 概念`、`## 实体`、`## 比较`、`## 来源`，每行 `- [[文件名]] — summary`。
- **日志 `02-wiki/log.md`**：最旧在上、追加到底部，标题行统一 `## [YYYY-MM-DD] <ingest|query|lint|migrate|output> | <摘要>`；入库记 `- Raw: 01-raw/<文件>`，无干货记 `## [YYYY-MM-DD] ingest | no material: 01-raw/<文件>`。
