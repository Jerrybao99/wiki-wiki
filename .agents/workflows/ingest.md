# 工作流：Ingest（资料入库）

## 什么时候用

- 用户说「入库 `00-inbox/xxx`」「消化 `01-raw/xxx`」，或要求处理新剪藏的 Markdown / PDF。
- 用户提供网页链接要求收录时，优先用 [`defuddle`](../skills/defuddle/SKILL.md) 抓取 Markdown 放进 `00-inbox/`。若不可用，提示用户用 Web Clipper 剪藏或提供原文，再按本流程入库。
- 默认采用**单篇确认跟读**（质量最高）；仅当用户明确要求处理多篇时启用文末的**批量模式**。

---

## 步骤

### 单篇模式（默认）

1. **查重**：计算源文件 SHA256，对照 `01-raw/.manifest.json`。
   - 若哈希已存在且状态为 `ingested`：告知用户对应的 `02-wiki/05-sources/` 页面与归档路径，停止入库。
   - 若状态为 `deferred`：直接跳过第 2–3 步进入第 4 步通读。
   - 若状态为 `no_material`：告知用户该原文曾判定为无干货并附既有归档路径；若用户明确要求重新消化，复用原 `01-raw/` 文件与既有 manifest 条目进入第 4 步（严禁重复登记同一路径或同一哈希）。
2. **入库前预检（仅 `00-inbox/` 新稿触发；归档锁哈希前唯一修整窗口）**：
   - 扫描 `00-inbox/` 原文并向用户简短回报以下三项状态；**凡命中待处理项，必须先暂停提醒用户处理或明确确认跳过，再进入第 3 步归档**：
     - **配图与附件检查**（按模式扫 `![` 与 `![[`）：
       - **远程配图**：若含 `http(s)://` 远程图片链接，提醒用户在 Obsidian 打开该文件按 **`Cmd+Shift+D` / `Ctrl+Shift+D`**（`editor:download-attachments`）下载到 `01-raw/assets/images/`。
       - **本地旁置附件**：若引用了文档同级或子目录的本地文件（如外部工具生成的 `![...](./assets/foo.svg)`），在归档锁哈希前经用户确认，**仅将当前文档实际引用的文件**移入 `01-raw/assets/images/`（非图片附件移入 `01-raw/assets/`；同名冲突时加来源 slug 前缀防覆盖），并将正文引用改为 `![[目标文件名]]`（若原 `alt` 含正文未交代的图注信息则保留文字；不碰同目录其他待入库文档的附件）。
       - **空图 / 占位图 / 断图**：若含 `![]()`、`![alt]()`、`data:image/...` 占位图或本地文件缺失的断图，先提示用户确认是否补图；确认不补则删除图片语法（`alt` 含有效图注时保留文字）。
     - **外文双语对照**：检测正文是否以外文为主且尚未包含 `> [!translation]` 译文块，或已夹带未包入 `> [!translation]` 的裸段落/普通引用译文；若是，询问是否先在各段（或整组列表）下方统一按如下格式补齐或归拢译文（首行匹配 `> [!translation]`，块内每行以 `>` 开头、不插裸空行，以便 `check_evidence.py` 剥离译文）：
       ```markdown
       Original paragraph...
       > [!translation] 中文译文
       > 对应译文（多行每行均以 `>` 开头）。
       ```
     - **无损机械降噪**：检查是否夹带网页剪藏杂讯（导航、广告、推荐阅读、分享按钮、页脚）、空链接或站内残缺链接（如 `[文字]()`、`[文字](/path)`、`[文字](#...)`、`[](url)`）、缺失来源链接/日期或明显排版断行；若有，提示是否先做无损清洗（残缺链接去壳保留正文、纯空壳删除，完整 `http(s)://` 外链默认保留；严禁语义改写，不改原文表述、数字、日期与引文）。
   - 若在预检阶段修改了原文件，进入第 3 步前以最终文件重算 SHA256 再核对一次 `01-raw/.manifest.json`。
3. **归档原文**：
   - 默认将文件从 `00-inbox/` 移动并重命名为 `01-raw/YYYY/MM/YYYY-MM-DD-slug.md` 或 `.pdf`（日期取入库当日，slug ≤ 60 字符，目标 `YYYY/MM/` 目录不存在时自动先创建）；继续向后兼容按年分桶 `01-raw/YYYY/` 与历史顶层平铺（已有顶层旧文件保持原地不动）。不得建主题子目录、非法月份或更深嵌套，也不支持符号链接；原稿文件名须全局唯一（不区分大小写），已归档原稿不得跨桶移动或移回顶层。
   - **优先使用 `obsidian move` / `obsidian rename`** 让 Obsidian 自动更新图片与链接；若 Obsidian 正在运行但未开启 CLI，先提示用户启用 CLI、在 Obsidian 中手动移动或关闭 Obsidian 后再继续；仅当 Obsidian 未运行时使用当前 Shell 对应的移动命令（目标年月目录不存在时先创建，如 Bash/Zsh 用 `mkdir -p`、PowerShell 用 `New-Item -ItemType Directory -Force`；再用 `mv` / `Move-Item` / `move`；`00-inbox/` 下的新稿默认未被 Git 跟踪，不能用 `git mv`），事后必须跑 `verify_wiki.py` 检查断链。
   - 保持 Web Clipper 原生 Frontmatter 原样不动；核对正文引用的本地图片已落盘到 `01-raw/assets/images/`。确认所有需要补充的 `> [!translation]` 双语对照译文均已在归档算哈希前写完，之后永不再改原文。
   - 计算最终归档文件的 SHA256，在 `01-raw/.manifest.json` 登记条目：`source_path`、`hash`（64 位小写 SHA256）、`status: "deferred"`、`loaded_at`、`ingested_at: null`、`pages_created: []`、`pages_updated: []`、`notes`。
4. **通读与看图**：
   - 通读已归档的只读原文（超长文档按章节分段读取），先查看所有引用的 `01-raw/assets/images/` 图片再提炼要点。
   - 严禁在通读阶段回头修改已归档的 `01-raw/` 文件（否则将破坏 SHA256 校验）。
5. **跟读确认（必须停下来等用户回复）**：向用户呈现：
   - 3–7 条核心要点；
   - 价值判断：新增知识 / 扩展已有页 / 与现有内容矛盾 / 没有干货（建议 `no material`）；
   - 拟新建与拟更新的页面清单（明确写出 `[[文件名]]`、所属子目录及拟打 `tags`）；
   - 发现的矛盾点、反方视角与资料缺口。
   - **等待用户确认或调整侧重点后，才能落盘写 `02-wiki/`。**
6. **写页面**：
   - 先写 `02-wiki/05-sources/` 来源摘要页，再新建或更新 `02-wiki/03-entities/`、`02-wiki/02-concepts/` 等页面；新建前先按文件名和别名查重，已存在则扩展。
   - 建页前先读取 `.agents/templates.md` 对应页面骨架，补齐全部必填 Frontmatter 字段；`reviewed` 一律写 `false`；`source_url` 仅写进 `source` 页；`related` 双链在 YAML 中必须加引号；`tags` 按 `AGENTS.md §4` 先检索并优先复用 `02-wiki/` 已有标签（2–4 个主题词），不照搬原稿/剪藏或草稿里的宽泛标签，不混入页面类型、状态或 `clippings`。
   - 精确数字、日期、直接引文必须先在 `01-raw/` 原文定位再写；引文保持原语种，译文放引号外括号；正文标注 `[extracted]` / `[inferred]` / `[ambiguous]` / `[disputed]` 与 `[coverage: high|medium|low]`。
   - 发现矛盾使用 `> [!contradiction] 来源A vs 来源B` 并在 `tags` 添加 `"矛盾"`；旧结论不删，补 `> **Status: Outdated (YYYY-MM-DD)**` 或 `> **Status: Disputed**`。
7. **记账**：
   - 更新 `02-wiki/index.md`（按类型放到五个固定二级标题下，格式 `- [[文件名]] — summary`）。
   - 在 `02-wiki/log.md` 底部追加：
     `## [YYYY-MM-DD] ingest | <标题>`、`- Raw: 01-raw/<归档相对路径>`、`- 新建: [[a]], [[b]]`、`- 更新: [[c]]`。
   - 将 `01-raw/.manifest.json` 对应条目更新为 `status: "ingested"`，填入 `ingested_at`、`pages_created`、`pages_updated`。
8. **自检与移交核验**：
   - 运行 `python3 scripts/verify_wiki.py`，必须 0 FAIL（退出码 0）。
   - 运行 `python3 scripts/check_evidence.py <本次新建与更新的页面>`，逐条判断可疑项，确属写错当场修正；PDF 来源确认归入人工核查项。
   - 若本次完成后累计达到 5 次 ingest，顺带提醒用户可以安排一次 `lint`。
   - **移交看板审阅**：列出本次新建与更新的全部待核验（`reviewed: false`）页面清单，说明本篇已落盘、正等待人工核验，提醒用户打开根目录 `review-board.base`（「未核验」视图）通读验收并勾选 `reviewed: true`（或直接提出修改意见）；经用户核验打勾（或明确告知延后集中审阅）后，本篇入库才算真正结束。

### `no material` 止损分支

- 资料干货不足时：原文照样归档到 `01-raw/`，`01-raw/.manifest.json` 记 `status: "no_material"`，`02-wiki/log.md` 底部追加 `## [YYYY-MM-DD] ingest | no material: 01-raw/<归档相对路径>`，不新建任何 `02-wiki/` 内容页。

### 批量模式（按需）

- 先扫描待处理清单，每篇给出一句话价值判断与处理建议（如直接入库、建议先自己通读消化再入库的高浓缩教程或系统教材、或疑似干货不足），由用户圈选范围。
- 对用户确认的篇目**逐篇顺序执行**单篇步骤 1–8，每篇独立完成校验与记账，不并行混合写入多篇资料；全部落盘后统一汇总待核验页面清单，提醒用户前往 `review-board.base` 审阅确认。

---

## 改哪些文件

- 归档原文：`01-raw/<归档相对路径>`（默认 `01-raw/YYYY/MM/YYYY-MM-DD-slug.md/.pdf`，兼容 `01-raw/YYYY/` 与历史顶层同名文件）与正文实际引用的 `01-raw/assets/images/<图片>`。
- 账本与导航：`01-raw/.manifest.json`、`02-wiki/index.md`、`02-wiki/log.md`。
- 内容页：本次新建或更新的 `02-wiki/{01-overview,02-concepts,03-entities,04-comparisons,05-sources}/*.md`。

---

## 怎么收尾

- `01-raw/` 与 `02-wiki/` 内的全部内容与账本均已被 `.gitignore` 忽略，**不执行 Git 提交**（严禁 `git add -f` 将个人知识推送到公开远程）。
- 每篇入库必须依次完成以下收尾动作才算结束：
  1. 确认 `01-raw/.manifest.json`、`02-wiki/index.md`、`02-wiki/log.md` 已同步更新；
  2. 运行 `python3 scripts/verify_wiki.py` 确认 0 FAIL，并对新建/更新页面运行 `python3 scripts/check_evidence.py`；
  3. **条件同步语义索引**：运行 `python3 scripts/wiki_qmd.py sync`（未安装 `.qmd/` 时自动输出 `[qmd:skip]` 并以退出码 `0` 跳过；若用户明确选择仅 BM25 检索、未启用向量模型，改为运行 `python3 scripts/wiki_qmd.py sync --no-embed`，不自动触发向量生成；若已安装但同步失败须响亮告警并给出恢复命令，绝不回滚已落盘的知识页）；
  4. **移交看板人工核验**：向用户列出本次新建/更新的待核验（`reviewed: false`）页面清单，说明当前处于「已落盘、待人工核验」状态，提示打开 `review-board.base` 审阅并勾选 `reviewed: true`（或提出修改意见），待用户核验打勾（或明确延后集中审阅）才算真正结束本篇入库。

---

## 不许做什么

- 严禁修改已归档到 `01-raw/` 的任何原文内容。
- 严禁跳过第 2 步「入库前预检」直接把 `00-inbox/` 原文移入 `01-raw/` 锁死哈希。
- 严禁跳过第 5 步「跟读确认」直接把 `02-wiki/` 页面落盘。
- 严禁在入库过程中顺手改名、合并或拆分已有页面（须单走 `.agents/workflows/migrate.md`）。
- 严禁把 `reviewed` 写成 `true`，或在未核对原文时凭记忆写数字、日期与引文。
- 严禁改动 `status: archived` 的历史定稿页面正文。
- 严禁使用 `git add -f` 将个人原始资料、配图、账本或知识页面提交到公开远程仓库。
