# 工作流：Outputs（交付成果生成）

## 什么时候用

- **仅在用户明确提出**生成对外或长期阅读成品时启用，包括：
  - 工作手册（Handbook）、操作 SOP；
  - 专题研究报告、决策备忘录；
  - Marp 演示文稿（幻灯片 Deck）；
  - Obsidian Canvas 专题知识地图（`.canvas` JSON，按 [`json-canvas`](../skills/json-canvas/SKILL.md) 规范生成）。
- 库内问答与知识库探索走 `.agents/workflows/query.md`，不进入 `03-outputs/`。

---

## 步骤

### 1. 明确交付规格

动手写作前先与用户对齐四项信息（若用户指令已写清则直接确认并执行）：
1. **题目与目标**：要解决什么问题或传达什么核心结论；
2. **目标读者**：给自己复盘、团队共享还是外部宣讲（决定术语密度与篇幅）；
3. **成品形态**：普通 Markdown 报告 / 手册 / SOP、Marp 演示文稿或 Obsidian Canvas 白板（`.canvas`）；
4. **取材范围**：列出拟引用的核心 `02-wiki/` 页面清单（可先查 `02-wiki/index.md` 给出建议范围）。

### 2. 取材与事实核对

1. **只基于 `02-wiki/` 已有页面组织内容**；需要核对精确数字、日期或引文措辞时，可顺着 `sources:` 只读核对 `01-raw/` 原文。
2. 不得凭空引入 `02-wiki/` 中不存在的新事实；若发现支撑材料存在明显缺口，向用户指出缺口位置，由用户决定先补充 `ingest` 还是在成品中注明「待补充」。
3. 遇到 `02-wiki/` 中标记为 `> [!contradiction]` 或 `Disputed` 的争议内容，应在成品中如实保留分歧与证据强弱，不单方面抹平。

### 3. 生成成品文件

1. **文件命名**：Markdown 成品默认落盘为 `03-outputs/YYYY-MM-DD-<主题>.md`（可按用途或主题自由建子目录分类，如 `03-outputs/slides/YYYY-MM-DD-<主题>.md`）；若用户指定了文件名或路径，优先按用户指定命名（扩展名用小写 `.md`，避免非法字符与覆盖已有文件）。
2. **Frontmatter 规范**：
   - 普通交付件（报告 / 手册 / SOP）：
     ```yaml
     ---
     title: "<成品标题>"
     type: output
     created: YYYY-MM-DD
     based_on: ["[[支撑页1]]", "[[支撑页2]]"]
     ---
     ```
   - Marp 演示文稿：在上述字段基础上增加 `marp: true`（按需加 `theme`、`paginate: true`），并用 `---` 分页。
   - Canvas 白板：落盘为 `03-outputs/YYYY-MM-DD-<主题>.canvas`（或置于子目录），JSON 格式不写 Markdown Frontmatter，在 `02-wiki/log.md` 照常记录实际相对路径；已有历史文件不追溯改名。
3. **正文与溯源**：
   - 每个核心章节末尾或页脚注明支撑来源页 `[[文件名]]`（遵循 `[[文件名|显示名]]`，不裸写别名）。
   - 面向人类阅读组织清晰结构，正文结构与排版见 `.agents/style.md`，不必保留内部维护用的 `[extracted]` 句级标签（除非用户明确要求保留审计标记）。
   - 若引用图表，使用 `![[文件名.png]]` 直接嵌入 `01-raw/assets/images/` 中的既有图片。

### 4. 快照保护与记账

1. **默认时点快照保护**：成品生成后即视为该日期的定稿快照，不随后续 `02-wiki/` 更新自动回头改写；日后需要更新版本时，另建新文件（默认加新日期前缀，或按用户指定新文件名），不覆盖历史快照。
2. `03-outputs/` 不登记进 `02-wiki/index.md`，也不接受 `verify_wiki.py` 的内容页 schema 校验（兼容 Marp 等专用 Frontmatter）。
3. 在 `02-wiki/log.md` 底部追加记录（写实际相对路径）：
   ```markdown
   ## [YYYY-MM-DD] output | 03-outputs/<实际相对路径>
   ```
4. 完成后运行 `python3 scripts/verify_wiki.py` 确认 `02-wiki/log.md` 时序与全库结构仍为 0 FAIL。

---

## 改哪些文件

- 新建的交付成品：`03-outputs/` 下的 Markdown（默认 `YYYY-MM-DD-<主题>.md` 或用户指定文件名）或 `.canvas` 文件。
- 操作日志：`02-wiki/log.md`。

---

## 怎么收尾

- `03-outputs/` 成品与 `02-wiki/log.md` 均已被 `.gitignore` 忽略，**不执行 Git 提交**（严禁 `git add -f` 推送个人成品到公开远程）。
- 收尾前确认 `02-wiki/log.md` 已追加记录且 `python3 scripts/verify_wiki.py` 为 0 FAIL。

---

## 不许做什么

- 严禁把普通随口问答或零散笔记自动堆入 `03-outputs/`。
- 严禁未经用户明确要求就回头覆盖或修改已有的历史 `03-outputs/` 快照文件。
- 严禁绕过 `02-wiki/` 编造未入库事实，或隐瞒 `02-wiki/` 中已标注的矛盾与不确定性。
- 严禁将 `03-outputs/` 文件登记到 `02-wiki/index.md` 中。
- 严禁使用 `git add -f` 将个人交付成品提交到公开远程仓库。
