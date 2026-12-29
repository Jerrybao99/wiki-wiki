# 工作流：Query（提问、检索与沉淀）

## 什么时候用

- 用户基于知识库提问、要求解释某概念、追踪某实体脉络或做跨来源对比分析。
- 用户觉得某次问答有长期价值，决定将其沉淀为 `02-wiki/04-comparisons/` 或 `02-wiki/01-overview/` 页面。
- 用户希望将已定稿的分析/综述页设为 `status: archived`（时点快照保护）。

---

## 步骤

### 1. 三阶段检索

1. **Stage 1 — 索引筛选（必经）**：先读取 `02-wiki/index.md` 与候选页 Frontmatter 的 `summary`，快速圈定相关页面。
2. **Stage 2 — 全文与关系检索**：再按关键词、同义词、英文名与 `aliases` 做检索。优先使用 [`obsidian-cli`](../skills/obsidian-cli/SKILL.md) 查询双链、标签与属性，Obsidian 未运行或 CLI 不可用时使用本地全文检索。
3. **Stage 3 — 可选语义补充（`.qmd/` 已安装时）**：
   - 本地已启用项目隔离 QMD 时（可用 `python3 scripts/wiki_qmd.py status` 检查），若向量索引已就绪，默认运行 `python3 scripts/wiki_qmd.py vsearch "<问题>"` 补充跨词意译召回（注：冷启动 `vsearch` 会加载本地查询扩展模型，纯 CPU 环境下约需 50–60 秒；精确短语快速检索可用亚秒级的 `search`，仅在需要查询扩展 + 本地 LLM 重排时按需选用 `query`）；**若用户明确选择仅 BM25 检索（未启用向量模型）**，查询改用 `python3 scripts/wiki_qmd.py search "<关键词>"`，不自动触发向量生成。
   - **状态降级**：`status` 不为 `ready` 时按状态处理。`needs_embed` 且无向量时 `vsearch` / `query` 会退出 2，改用 `search`；`stale_config` 时三种检索均退出 2，可按下方「索引时效提示」运行对应 `sync` 后重试；缺模型时不得自动追加 `--allow-download`（会联网下载模型），须先征得用户同意。
   - 默认仅检索 `wiki` 集合（对应 `02-wiki/`，已排除 `index.md` 与 `log.md`）；仅需回溯原始档案时才显式传 `-c raw`（对应 `01-raw/`）或 `-c all`。
   - **结果映射与通读铁律**：QMD 返回的 `qmd://wiki/<子目录>/<文件名>.md` 一律映射回 `[[文件名]]` 并完整阅读对应 `02-wiki/` 页面后才作答，严禁直接把检索片段当作事实证据。使用 `-c raw` 或 `-c all` 时，`qmd://raw/<相对路径>.md` 映射回 `01-raw/<相对路径>.md`（含顶层与 `YYYY/`、`YYYY/MM/` 分桶），只读通读后再作答。
   - **索引时效提示**：若刚完成定稿（`status: archived`）或体检（`lint`），语义索引可能短暂滞后，必要时先执行 `python3 scripts/wiki_qmd.py sync` 刷新（用户明确选择仅 BM25 检索时使用 `python3 scripts/wiki_qmd.py sync --no-embed`）。
4. **无结果判定**：未启用 QMD 时须完成 Stage 1 + Stage 2；当 `.qmd/` 处于 `READY` 状态时，须三阶段均未命中，才能告知用户「库里没有相关记录」，并说明已检索过的关键词、阶段与目录。非 `READY` 状态下按 Stage 3 实际可用的检索方式完成，并在回答中说明语义检索未执行或已降级。

### 2. 综合回答

1. 完整阅读命中的候选页面；需要核实精确引文或细节时，可顺着 `sources:` 只读回溯对应 `01-raw/` 原文。
2. 回答中凡引用库内内容，一律用 `[[文件名]]` 标明出处；若涉及矛盾页，主动呈现各方观点与 `> [!contradiction]` 依据。
3. **知识边界分离**：库内已沉淀的事实与模型自身补充的外部知识必须明确分开表述，外部补充显式标出「（库外补充）」，不混作库内结论。

### 3. 记录查询日志

- **每次查询（含纯问答、未建新页）都必须记入 `02-wiki/log.md`**，追加到底部：
  ```markdown
  ## [YYYY-MM-DD] query | <问题摘要>
  ```
- 若本次查询后续触发了「沉淀入库」，在同一条日志下追加一行：
  ```markdown
  - 沉淀: [[新页面文件名]]
  ```

### 4. 按需沉淀为新页面（须用户确认）

1. 当回答形成了有价值的对比、综合框架或专题梳理时，主动询问用户：「这份分析要不要沉淀进 `02-wiki/`？」
2. 仅在用户明确同意后落盘：
   - 对比分析类 → 先读 `.agents/templates.md` 的 `comparison` 骨架，写入 `02-wiki/04-comparisons/<名称>.md`；
   - 综述 / 主题地图（MOC）类 → 先读 `.agents/templates.md` 的 `overview` 骨架，写入 `02-wiki/01-overview/<名称>.md`。
3. Frontmatter 填写规范：
   - `reviewed: false`、`status: draft`；
   - `sources` 取所引用各页面 `sources` 的并集（去重；纯主题导航 MOC 的 `overview` 页允许 `sources: []`）；
   - `related` 列出核心支撑页面（YAML 双链加引号，如 `"[[概念_示例]]"`）。
4. 同步更新 `02-wiki/index.md` 对应章节，并在本次 `02-wiki/log.md` 条目下补 `- 沉淀: [[文件名]]`。
5. 运行 `python3 scripts/verify_wiki.py`（必须 0 FAIL）与 `python3 scripts/check_evidence.py <新页面>` 复核证据。
6. **移交看板审阅**：列出本次新建或更新的全部待核验（`reviewed: false`）页面清单，提示用户打开根目录 `review-board.base`（「未核验」视图）通读验收并勾选 `reviewed: true`（或提出修改意见）。

### 5. 定稿与时点快照保护

- 用户明确说「定稿」或「归档为快照」时，将该页 Frontmatter 改为 `status: archived`、`reviewed: false` 并更新 `updated`（遵循人工核验门禁，由用户在看板确认后改回 `true`）。
- 在 `02-wiki/log.md` 中记录该定稿动作，复跑 `python3 scripts/verify_wiki.py` 确认 0 FAIL，并列出该待核验页面提示用户前往 `review-board.base` 勾选 `reviewed: true`。
- 此后日常 `ingest` 不再改动该 `archived` 页面正文；若新资料推翻旧结论，另建新版本页面，并在下次 `lint` 时提示「快照可能过时」，由用户决定是否新建替代页或标为 `superseded`。

---

## 改哪些文件

- **纯问答**：仅修改 `02-wiki/log.md`。
- **问答 + 沉淀**：新建的 `02-wiki/04-comparisons/*.md` 或 `02-wiki/01-overview/*.md`、`02-wiki/index.md`、`02-wiki/log.md`。
- **定稿归档**：对应页面的 `status`、`reviewed` 与 `updated` 字段，以及 `02-wiki/log.md`。

---

## 怎么收尾

- `02-wiki/` 内的页面、索引与日志均已被 `.gitignore` 忽略，**不执行 Git 提交**（严禁 `git add -f` 推送个人内容到公开远程）。
- **必做收尾**：每次查询（含纯问答）完成后，均须确认 `02-wiki/log.md` 已追加本次记录，并运行 `python3 scripts/verify_wiki.py` 确认 0 FAIL（确保新增日志本身符合格式与时序）。
- **条件同步语义索引（仅沉淀新页分支）**：**仅当本次查询沉淀了新 `02-wiki/` 页面**时运行 `python3 scripts/wiki_qmd.py sync`（未安装 `.qmd/` 时自动 `[qmd:skip]` 跳过；若用户明确选择仅 BM25 检索、未启用向量模型，改为运行 `python3 scripts/wiki_qmd.py sync --no-embed`，不自动触发向量生成；失败须响亮告警并给出恢复命令）。**纯问答仅改动 `02-wiki/log.md`，不触发 `sync`。**
- **移交看板人工核验（仅写入内容页分支）**：**当本次查询新建、更新了 `02-wiki/` 内容页或执行了定稿（`status: archived`）**时，向用户列出全部待核验（`reviewed: false`）页面清单，说明当前处于「已落盘、待人工核验」状态，提示打开根目录 `review-board.base`（「未核验」视图）审阅并勾选 `reviewed: true`（或提出修改意见），待用户核验打勾（或明确延后集中审阅）才算真正结束本次写入。**纯问答未改动内容页，不触发看板移交。**

---

## 不许做什么

- 严禁未经用户确认就把问答内容自动写成新 `02-wiki/` 页面。
- 严禁把普通随口问答写进 `03-outputs/` 目录（`03-outputs/` 仅走 `.agents/workflows/outputs.md`）。
- 严禁跳过检索直接作答，或把模型外部知识伪装成知识库已有结论。
- 严禁静默修改 `status: archived` 页面的正文内容。
- 严禁遗漏 `02-wiki/log.md` 记账，或使用 `git add -f` 将个人知识内容提交到公开远程仓库。
