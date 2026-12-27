# 页面结构骨架（AI 新建 `02-wiki/` 页面专用）

> 新建或补全 `02-wiki/` 页面前，按 `type` 取下方对应骨架；字段枚举与格式正则以 `scripts/wiki_common.py` 为唯一来源。

## 通用约定

- **公共 Frontmatter**：`title`、`type`、`summary`、`tags`、`aliases`、`status`、`reviewed`、`sources`、`created`、`updated` 共 10 个字段（及可选 `related`）的写法与枚举统一见 `AGENTS.md §4`，本文件不重复 YAML 示例。
- **各类型 Frontmatter 差异**（仅此一处声明）：
  - `type` 与目录严格对应：`overview → 02-wiki/01-overview/`、`concept → 02-wiki/02-concepts/`、`entity → 02-wiki/03-entities/`、`comparison → 02-wiki/04-comparisons/`、`source → 02-wiki/05-sources/`。
  - `source_url` 仅 `source` 页允许出现（本地 PDF 可省略），其余四类不得写。
  - `sources: []` 仅 `overview` 页允许；其余四类至少填一条。
  - `sources` 必须填写 `01-raw/` 中真实存在的原文归档相对路径（默认顶层 `01-raw/YYYY-MM-DD-slug.md/.pdf`，或约定分桶下的 `01-raw/YYYY/...` / `01-raw/YYYY/MM/...`），不得用建页日期拼路径。
  - `title` 与文件名一致；`created` / `updated` 填实际写入日期；`reviewed` 一律 `false`。
- **正文写法**：首行 `# <title>`；下方每条 `` `## 小节名 [coverage: <high|medium|low>]` `` 即页面中实际写出的二级标题，破折号后是写作要求（不要抄进页面）。
- **标记按实写**：覆盖度逐节按现有资料判断后填写，不预设；句末来源标签（`[extracted]` / `[inferred]` / `[ambiguous]` / `[disputed]`）按每句真实出处标注，不预填。
- **矛盾块**：写法与 `tags` 双向一致规则见 `AGENTS.md §3.4`；各骨架只标插入位置，无冲突时不写。
- **占位与删节**：`<…>` 与 `` `[[类型_示例]]` `` 均为占位，落盘时换成真实内容；无对应资料的可选小节整节删除，不留空壳。

## overview → 02-wiki/01-overview/

- `## 一句话结论 [coverage: <high|medium|low>]` — 1–3 句提炼当前阶段整体理解；纯主题导航（MOC）改写本主题覆盖边界。
- `## 当前理解框架 [coverage: <high|medium|low>]` — 主线脉络、核心支柱与演化逻辑。
- `## 支撑页面链接 [coverage: <high|medium|low>]` — 按核心来源 / 关键概念 / 代表实体 / 重要比较分组列出双链。
- `## 不同观点与分歧 [coverage: <high|medium|low>]` — 领域内尚未收敛的主要争论、对立学派与证据强弱说明。
- 矛盾块位置：「不同观点与分歧」小节之后（链接支撑双方立场的页面）。
- `## 未决问题与待验证假设 [coverage: <high|medium|low>]` — 待补资料（知识地图空白）与需在后续入库和实践中检验的判断。

## concept → 02-wiki/02-concepts/

- `## 定义 [coverage: <high|medium|low>]` — 界定含义与核心要素；经典定义保留原语种直接引文，译文放引号外括号。
- `## 使用场景与步骤 [coverage: <high|medium|low>]` — 适用条件与前置条件，关键步骤或因果机制按顺序拆解。
- `## 在本库中的例子 [coverage: <high|medium|low>]` — 链接本库中实际出现该概念的来源或实体页。
- `## 反方观点与局限 [coverage: <high|medium|low>]` — 适用边界、失效场景，以及不同流派或作者的批评。
- 矛盾块位置：「反方观点与局限」小节之后。
- `## 资料缺口 [coverage: <high|medium|low>]` — 尚缺实证数据、反例或一手出处的问题清单。
- `## 关联概念` — 上位 / 下位 / 对比概念及相关比较页，如 `[[概念_示例]]`、`[[比较_示例]]`。

## entity → 02-wiki/03-entities/

- `## 基本信息 [coverage: <high|medium|low>]` — 类型（人物 / 书籍 / 项目 / 组织 / 工具）、核心定位、关键时间与属性（须先在原文定位）。
- `## 行为、特征与状态 [coverage: <high|medium|low>]` — 关键特征或代表性主张，及基于多条事实归纳的行为模式或当前阶段。
- `## 相关事件 [coverage: <high|medium|low>]` — 按 `**YYYY-MM-DD**：事件` 时间顺序列里程碑、发布或转折，并链接关联页。
- `## 不同来源的说法（含反方观点） [coverage: <high|medium|low>]` — 支持 / 正面视角与反方 / 质疑视角并列，各注依据。
- 矛盾块位置：「不同来源的说法（含反方观点）」小节之后。
- `## 资料缺口与待核查 [coverage: <high|medium|low>]` — 尚未核实的关键背景、数据时效或一手来源缺口。
- `## 来源列表` — 逐条链接来源页并注明对应 `01-raw/` 路径，如 `[[来源_示例]]`。

## comparison → 02-wiki/04-comparisons/

- `## 比较对象 [coverage: <high|medium|low>]` — 每个对象一行：双链 + 一句话核心目标。
- `## 相同点 [coverage: <high|medium|low>]` — 共享的前提、目标或核心机制。
- `## 不同点 [coverage: <high|medium|low>]` — 用维度表逐维对比，维度按实际资料增删，单元格句末照常标来源标签：

  | 比较维度 | 对象 A | 对象 B |
  | :-- | :-- | :-- |

- `## 结论与选择建议 [coverage: <high|medium|low>]` — 按条件给出选择建议（满足何种条件优先选哪一方）。
- `## 证据强弱说明与反方观点 [coverage: <high|medium|low>]` — 用文字说明哪些结论来自一手实证、哪些仅为二手归纳（不做伪精确打分），并列出可能推翻建议的例外或反对意见。
- 矛盾块位置：「证据强弱说明与反方观点」小节之后。
- `## 资料缺口 [coverage: <high|medium|low>]` — 尚缺同口径对比基准、长期跟踪数据或缺失维度的资料清单。

## source → 02-wiki/05-sources/

- `## 来源信息 [coverage: <high|medium|low>]` — 标题、作者 / 机构、发布时间、原始归档 `01-raw/` 路径；原始链接见 `source_url`。
- `## 核心要点 [coverage: <high|medium|low>]` — 3–7 条原文核心论断或关键数据，区分原文提取与上下文归纳。
- `## 关键引文 [coverage: <high|medium|low>]` — 直接引文用引用块保持原语种逐字，译文放引用块外括号，不改写原句。
- `## 图表要点 [coverage: <high|medium|low>]` — 先看图再提炼结论，用 `![[文件名.png|500]]` 嵌入；无图表删本节。
- `## 关联实体与概念` — 分「实体 / 概念」列出链接页，如 `[[人物_示例]]`、`[[概念_示例]]`。
- `## 反方观点与资料缺口 [coverage: <high|medium|low>]` — 原文自述的边界条件或已知质疑，及原文未交代、待后续验证的问题。
- 矛盾块位置：「反方观点与资料缺口」小节之后（本来源 vs 既有页面）。
