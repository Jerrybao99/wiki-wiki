<p align="right">
  <strong>简体中文</strong> · <a href="user-guide.en.md">English</a>
</p>

# wiki-wiki 使用指南

> [README.md](README.md) 负责 5 分钟上手；这份指南留给日常翻查，涵盖日常用法、验收、排障与可选增强（AI 规则见 [AGENTS.md](AGENTS.md) 与 `.agents/`）。
>
> 下文命令默认写 `python3`，Windows 换用 `python` 或 `py -3`（核心脚本 CI 覆盖 Linux 与 Windows，macOS 已在本机实测）。

[目录与边界](#目录与边界) · [日常怎么用](#日常怎么用) · [如何验收页面](#如何验收页面) · [常用对话速查](#常用对话速查) · [本地校验与排障](#本地校验与排障) · [软件配置](#软件配置) · [可选增强](#可选增强) · [附录](#附录)

> [!NOTE]
> - **忽略与数据边界**：`.gitignore` 默认忽略四个知识目录的个人内容、三份本地记录文件（`.manifest.json`、`index.md`、`log.md`）以及 `.obsidian/`、`.trash/`、`.qmd/`（不影响已跟踪文件或历史，推送前请核对 `git status`）；使用云端 AI、剪藏解释器或云同步时，处理内容会发往对应服务商。
> - **多设备同步**：Obsidian Sync 默认不同步点文件 `01-raw/.manifest.json`，换机或双端共用时请另行同步备份；`.qmd/` 在每台设备各自构建，不要跨机拷贝。

## 目录与边界

### 目录与五类页面定位

`01-raw/` 里不建主题子目录（含 `references` 等），新入库原稿默认按归档日期自动分桶放入 `01-raw/YYYY/MM/YYYY-MM-DD-slug.md/.pdf`（目标年月目录不存在时自动先创建），同时向后兼容按年分桶 `01-raw/YYYY/` 与历史顶层平铺，分桶与平铺可混合共存、零迁移成本。原稿文件名须全局唯一（不区分大小写），路径一经锁入 `.manifest.json` 就不得跨桶移动或移回顶层。

真正的分类和浏览交给 `02-wiki/`。里面分成五类页面，再配上标签、`index.md`、`log.md` 以及每页 Frontmatter 里的 `summary`，你自己翻找和让 AI 检索都够快：

| 目录 | 页面类型 | 一句话定位 |
| :-- | :-- | :-- |
| `02-wiki/01-overview/` | `overview`（综述） | 某个主题的全局地图与综合脉络（MOC） |
| `02-wiki/02-concepts/` | `concept`（概念） | 方法论、理论、技术机制等原子概念 |
| `02-wiki/03-entities/` | `entity`（实体） | 人物、组织、工具、项目或著作档案 |
| `02-wiki/04-comparisons/` | `comparison`（比较） | 多个方案或观点的横向异同对比 |
| `02-wiki/05-sources/` | `source`（来源） | 单篇原始资料的结构化摘要与出处卡片 |

### 内容可靠性的四层保障

为了确保原文不被误改、每条结论都经得起追溯，仓库准备了四层保障：

- **原文只读约定与哈希检测**：`01-raw/` 下归档的 `*.md` / `*.pdf` 原稿会登记 SHA256，后续执行 `verify_wiki.py` 时会重算哈希检测改动（属于校验时检测，不是文件系统只读锁；图片附件单独存放在 `01-raw/assets/images/`）。
- **人工核验门禁**：只要是 AI 新建或改过的 `02-wiki/` 页面，`reviewed` 一律写成 `false`，必须经你在 [review-board.base](review-board.base) 里亲自勾选才算通过。
- **冲突留痕不覆盖**：不同资料说法冲突时，AI 会用 `> [!contradiction]` 把各方观点并排摆出来，同时给页面加上 `"矛盾"` 标签；旧结论也不直接删掉，而是标上 `Status: Outdated` 或 `Status: Disputed` 保留来龙去脉。
- **本地脚本兜底**：仓库自带结构（`verify_wiki.py`）、证据（`check_evidence.py`）和排版（`check_style.py`）三条纯 Python 标准库校验脚本。入库时执行结构与证据检查，定期体检（lint）时三条都会跑一遍（命令和排障见「[本地校验与排障](#本地校验与排障)」）。

### Wiki 与活手册的分工

上面这套「原稿锁哈希、知识页走核验、成品留快照」的机制，适合把多来源生料沉淀成可追溯的知识网络，并不要求每份文档都走一遍完整的入库与交付流程。日常高频翻看、随时原地修改的工作手册、SOP 或操作清单，追求的是一页直读和低摩擦更新，和知识页的组织逻辑不同：

| 维度 | 个人活手册（工作手册 / SOP / 清单） | `02-wiki/` 知识页 |
| :-- | :-- | :-- |
| 核心用途 | 执行任务时快速查阅、按步骤操作 | 跨来源交叉印证、概念复用与长期积累 |
| 组织方式 | 线性连贯，保留完整操作上下文 | 网状互联，按主题拆成五类结构化页面 |
| 更新方式 | 原地随时增删改写，保持最新版本 | 新原稿增量融合，保留出处与观点分歧 |

日常使用可以按文档的演化方式自然分轨，需要时再做轻量衔接：

- **活手册保留完整形态**：已经凝练成形、需要高频原地改写的个人工作手册与操作清单，直接按整篇维护和查阅即可。把操作流程拆成原子页会打断上下文，每次小修改都要重走归档、核验和重新导出也会拖慢节奏。
- **多源与复杂资料走 Wiki 链路**：外部一手长文、跨来源调研、复杂理论和存在分歧的观点，适合走完整的 `00-inbox/ → 01-raw/ → 02-wiki/` 链路；通过溯源校验、矛盾留痕和跨篇互联把资料沉淀下来，主题成熟后再按需生成 `03-outputs/` 成品。
- **需要碰撞时做轻量桥接**：如果想让手册里的经验与外部资料互相印证，或者希望 `query` 提问时也能查到它们，不必拆散整本手册。可以只把跨领域反复生效的单条原则抽出来入库，或等手册稳定后按阶段归档一版快照；Wiki 里整理出的新结论再直接补回活手册即可。

## 日常怎么用

克隆完仓库、跑过初始化自检（`python3 scripts/verify_wiki.py --init`）之后，日常维护就是「收集 → 入库 → 核验 → 提问与交付 → 体检」这 5 步来回转：

### 1. 收集进 `00-inbox/`

这一步把握一个节奏：**零门槛收集，准备入库前再做轻度把关**。

平时看到好资料或冒出想法，先随手丢进 `00-inbox/`，不用在收集当下排版、归类或打标签，先保证剪藏顺手：看网页用浏览器扩展 **Obsidian Web Clipper** 剪进来，有 PDF 直接拖进去，或者直接把链接发给 AI，调用仓库内置的 [`defuddle`](.agents/skills/defuddle/SKILL.md) 技能抓下来。剪藏完网页后，在 Obsidian 里按快捷键把远程图片下载到本地 `01-raw/assets/images/`（建议绑定 `Cmd+Shift+D` / `Ctrl+Shift+D`，配置见下文）。

等真正准备入库（`ingest`）前，再在 `00-inbox/` 归档进 `01-raw/` 之前做一次基础信息处理与源头把关——**核心是保证来源具备基本质量，不需要手工精编，也不必按长度切块或拆成原子卡片**（语义拆解、融合与跨页关联由 AI 在 `02-wiki/` 编译完成）：

- **外部一手原稿（网页剪藏 / 文章 / PDF）：只做机械降噪，不改原意**。导航栏、广告、页脚、空/断图与残缺链接等杂讯可以删，缺来源链接和日期也可以补上，但**不要改原文的表述、数字、日期和引文**（进了 `01-raw/` 登记 SHA256 后，`check_evidence.py` 全靠原稿对账）。外文资料如果需要双语对照，在归档前统一包进 `> [!translation]` 块（首行写 `> [!translation] 中文译文`，块内每行以 `>` 开头，勿用裸段落或普通引用混排，确保 `check_evidence.py` 能正确剥离译文）。
- **个人草稿与复盘（长对话 / 复盘 / 零散笔记）：零碎先攒着，入库前可轻度理顺或提炼**。三两句灵感先放 `00-inbox/` 里存着，等攒到有完整论点（成主题）、记满一两周札记（成周期），或者足以修正已有页面（改认知）时再入 `01-raw/`（若只是想反驳库里某个旧观点，直接找 AI 提问聊透就行）。区别于严禁改写的外部一手文章，个人记录在入库前可以先做一次轻度结构化、去重或语义提炼（例如让 AI「从这份记录里抽取通用、可复用的经验，整理成一篇结构清晰的笔记放进 `00-inbox/`」），经你本人核对定稿后再作为个人原稿入库——源头更通顺，后续入库和证据检查都会更顺手。
- **用 AI 对话补全笔记情境（适用于个人想法与草稿）**：除了直接手写，也可以借对话把零散想法或已有草稿里的背景补实到通顺、情境完整；定稿前务必本人通读核对，删掉 AI 为行文完整顺手脑补出的细节或立场（宁可简短留白，不让 AI 替你凑完整），确认后再留存待入库：
  - **边聊边记**：只有零散想法时，先和 AI 围绕背景、触发场景或具体案例聊几轮，补充完整情境，再让它润色成短结构化或局部结构化的小文段（如带简短小标题或要点）录入 `00-inbox/`。
  - **拿已有内容对聊**：把已经写进 `00-inbox/` 的笔记发给 AI 展开对话，让它顺着内容追问省略的前提、细节与关联背景，帮你唤醒并丰富当时的情境后再定稿入库。
- **先筛源去重，避免误差扩散**：传统 RAG 混入脏片段最多影响单次检索，但 LLM Wiki 中低质、重复或未经核实的资料会在入库时编译进多张概念页并持续互链，导致错误在图谱里扩散。水文和纯重复转发稿先在 `00-inbox/` 筛掉，跟读发现干货不足时及时走 `no material` 止损；如果多份靠谱来源谈到同一概念，但各自带来新证据、案例或反方视角，就不必手工合并或二选一，直接分别入库即可，AI 会在 `02-wiki/` 同一概念页里增量融合并叠加出处，出现分歧则并排留痕。
- **三类特殊素材的轻度预处理**：
  - **复杂排版 PDF / 超长文档**：多栏或错位表格可先用转换工具（如 `markitdown`）转为干净 Markdown；百页长文或整本书建议按章节分段入库，减少单次上下文过长带来的细节遗漏。
  - **口语转写 / 会议纪要 / 聊天记录**：先做机械规整（补全说话人标识、合并碎行、补基本标点），去口水话和提炼观点留给 `ingest` 阶段（视频字幕可配合下文「Web Clipper 采集建议」中的字幕模板）。
  - **含敏感信息的内部资料**：密钥与个人隐私字段在归档进 `01-raw/` 锁哈希前先脱敏。
- **零散摘录补一句上下文**：随手记一句话不用有负担；准备正式入库前，在原句外面补两三句背景和收录原因，隔几个月再看才不会忘掉当时的语境，AI 也不容易理解偏。
- **系统教程与浓缩指南先自己读**：遇到循序渐进的教材、技术书、长视频，或本身已经高度浓缩的高质量教程与实操手册，先自己按原貌通读并初步消化，再入库到 Wiki 做复盘、跨篇串联和检索，效果通常比直接拆成原子页更好。

### 2. 跟读入库（Ingest）

直接用平时说话的方式，让 AI 把 `00-inbox/` 里的某个文件入库。

它会先算哈希查重并做一遍预检——如果发现远程图片还没下到本地、外文正文缺对照译文，或者网页杂质太多，会先停下来提醒你处理。确认没问题后，AI 把原文归档进 `01-raw/`，通读全文并把核心要点、打算新建或修改的 `02-wiki/` 页面清单发给你看。**等你点头确认或调整侧重点后**，它才会写页面、更新索引和日志，跑完 `verify_wiki.py`（0 FAIL）和 `check_evidence.py`，并在装了 QMD 时顺手同步索引。最后，它会列出这次新建或修改的页面清单，提醒你去 [review-board.base](review-board.base) 通读打勾；等你核验完，或者说明留到后面一起审，这篇入库才算真正收尾。

- **优先单篇确认跟读，质量最高**：默认建议一次只入库一篇，边看要点和拟改清单边调整侧重点，再顺手核验落盘页面，图谱关联和证据质量最稳。仅在确实需要一次处理多篇同主题资料时再显式启用批量模式——即便批量，AI 也会先列清单让你圈选，再逐篇顺序完成入库、校验与记账，不会多篇混写。
- **带着问题入库，不必为了清零 `00-inbox/` 批量处理**：暂时用不上的资料留在 `00-inbox/` 里即可，遇到具体问题或准备写输出时再挑出来入库；漫无目的地大批入库容易攒出没人翻看的摘要，审阅时也难看出 AI 漏掉了哪些前提和边界。
- **Obsidian 开着时的改链规则**：如果 Obsidian 正打开且启用了 CLI（「设置 → 命令行界面」），AI 在入库和迁移文件时会优先用 Obsidian CLI 移动或改名，让内部双链自动更新；如果 Obsidian 正在运行但没启用 CLI，AI 会先停下来提示你开启 CLI、在 Obsidian 里手动移动，或关闭 Obsidian 后再继续；只有 Obsidian 未运行时才会直接用系统移动命令。
- **不用篇篇逐字精读**：新闻、长文、资料摘录这类非教程素材，在 AI 汇报要点和拟改清单时花半分钟把把关就行，交叉引用和冲突标注会在写页面时一并建好。
- **标签自然长出来**：优先复用库里已经有的标签，每页打 2–4 个主题词就够了，不要打页面类型、状态或者 `clippings` 这种采集词。时间久了标签如果变碎，留到定期体检时一起合并。

### 3. 看板核验（Review）

AI 新建或改过的 `02-wiki/` 内容页，`reviewed` 默认都是 `false`。入库收尾收到提醒后，打开根目录的 [review-board.base](review-board.base) 通读未核验页面，确认没问题就在「已核验」列打勾（或把属性里的 `reviewed` 改成 `true`）；当下不方便看，也可以先跳过，留到有空时一起过一遍。

- **只重置实际改过的页面**：平时入库新文章，不会动到无关旧页的核验状态。只有当某次 `ingest`、`query`、`migrate` 或 `lint` 真正修改了旧页的正文或 Frontmatter（哪怕只是更新了 `sources` 里的文件路径），这张页面才会重新回到「未核验」列表。

- **别让 AI 替你「读完就算学过」**：AI 整理完不代表你消化了。定期过一遍看板，一来能真正把东西看进脑子里，二来也能尽早发现 AI 写得不合心意的地方（比如只堆链接不写关联理由），直接把你的要求改回 `.agents/` 规则里就行。具体看哪些点，见下一节。
- **核验重点放在纠偏，不必逐字校对**：AI 提炼天然会压平一些限定条件和细节，审阅时重点修正与你一手经验不符的结论、已经过时的信息或被省去的前提，比逐字调整措辞更有价值。

### 4. 提问与交付

想查资料、理脉络，或者对比两份材料里同一机制的差异，直接问 AI 就行。它会先扫索引，再查全文和双链，装了 QMD 且向量索引就绪时还会补一轮语义检索（只启用 BM25 时改用关键词检索 `search`）；作答时会明确分开库里查到的结论和它自己补充的库外知识，并自动在 `02-wiki/log.md` 里记上一笔、执行一次结构校验。

- **关键决策按需回读原文**：泛读资料靠 `02-wiki/` 留住主干观点和出处即可；遇到直接影响决策、实操或正式输出的核心内容，把 Wiki 当索引地图，顺着 `sources`（或通过 QMD 检索原始层）回读 `01-raw/` 原文补齐语境与边界。
- **用局部关系图串着看**：从某个核心概念打开 Obsidian 的**局部关系图**，把显示深度调大一点，顺着双链一层层翻下去，很适合做主题复盘。
- **隔几天翻翻 `02-wiki/log.md`**：扫一眼底部记录，就能回想起最近研究过什么主题、新添了哪些页面。
- **用「3 个月标准」决定要不要回写**：拿不准一次问答值不值得落盘，就问自己一句——3 个月后再看这个主题，你还会翻出这份总结，或者让 AI 引用它吗？只用一次的答疑留在对话和日志里就够了；有长期价值的对比或主题梳理，经你同意后可以写进 `04-comparisons/` 或 `01-overview/`，定稿后还能标成 `archived` 做快照保护（无论是沉淀新页、更新旧页还是执行定稿，AI 写入后都会将对应页面设为 `reviewed: false`，并列出清单提醒你去 [review-board.base](review-board.base) 审阅打勾）。
- **怎么产出高质量 `03-outputs/` 成品**：主题成熟后，可基于 `02-wiki/` 生成报告、手册、SOP、Marp 幻灯片或 Canvas 白板（支持自建子目录，默认按日期做快照保护）。因为成品只从 `02-wiki/` 取材，动笔前先核验关键页，最好先沉淀一张综述或比较页打底；提需求时说清目标、读者、形态和取材范围，让 AI 先列参考页和提纲确认再写正文。
- **`03-outputs/` 只回流增量，不整篇倒灌**：打磨成品时如果补进了新的一手案例、外部反馈，或者推翻了旧结论，**只把新增的那部分**单独抽出来放进 `00-inbox/` 走正常入库——不要把整篇成品或 AI 生成的二手总结倒灌回 `01-raw/`，避免「摘要套摘要」和循环自引用；只要 `01-raw/` 原稿底盘无损，`02-wiki/` 随时可以重查、重编。

### 5. 定期体检（Lint）

每累计入库 5 篇左右，AI 会在入库收尾时提醒你可以做一次体检，但不会自己启动。你想检查时直接让它做一次体检就行，它会跑完三条校验脚本并按三层权限分开处理：

- **A 类（AI 直接修好）**：索引漏项或多余、Frontmatter 格式小错、`log.md` 时间顺序，以及未核验页面的纯机械排版问题（绝不动 `01-raw/.manifest.json` 里的既有哈希）。
- **B 类（只给报告不擅改）**：`check_evidence.py` 扫出来的可疑数字、日期、直接引文、证据错误（如 `sources` 路径失效）和未被任何页面引用的原文，以及需要人工翻看的 PDF 核查项。
- **C 类（列清单等你拍板）**：跨页矛盾、知识缺口、碎标签合并，以及已核验页面的排版改动；你挑中哪几条，它再动手改哪几条。

如果在体检或日常使用中发现需要**改名、合并重复页或拆分过长页面**，AI 不会在入库或体检里顺手处理，而是单独走页面迁移工作流（`migrate`）：先盘点全库入链并排查是否波及只读的 `01-raw/`，列出映射方案等你确认后再动手（优先用 Obsidian CLI 自动改链；合并时默认把旧页标为 `status: superseded` 留痕而不静默删掉），所有受影响页面统一重置 `reviewed: false`。

### 不同更新该走哪一步

日常维护 `02-wiki/` 时，不同性质的更新对应不同入口，按你要改动的内容选择即可：

- **有新资料或新观点要并入已有页面**：走入库（`ingest`）。这是最主要的知识更新入口——入库时 AI 会先检索已有页面，把新证据、案例或反方视角融合进对应的概念页与实体页，并不只是新建页面。
- **基于已有页面做综合对比、沉淀综述或定稿**：走提问（`query`）。适合把多页零散内容整理成 `01-overview/` 综述页或 `04-comparisons/` 比较页，也用于将成熟页面定稿为 `status: archived`；准备生成 `03-outputs/` 成品前，通常先在这一步整理出综述或比较页作为素材基础。
- **修改页面身份与结构**：走迁移（`migrate`）。涉及改名、合并重复页或拆分过长页面时单独立项处理，由 AI 统一排查入链、更新索引与账本，避免在日常入库或体检中改动页面身份。
- **修复账本格式、合并碎标签或补标冲突**：走体检（`lint`）。用来集中清理索引偏差、排版问题、零散标签，以及按体检清单补充矛盾标注或过时状态。
- **单页措辞微调、勘误或补充个人理解**：在审核阶段直接在 Obsidian 中手动修改，确认无误后于 [review-board.base](review-board.base) 勾选 `reviewed: true`；如果启用了 QMD 索引，手动编辑后记得运行一次 `python3 scripts/wiki_qmd.py sync`（仅用 BM25 时追加 `--no-embed`）让索引跟上最新正文。

## 如何验收页面

### 验收 3 问清单

校验脚本能挡住死链和格式错误，但内容到底写得靠不靠谱、有没有价值，还得靠你把关。通读页面时盯住这三件事就够了：

1. **出处扎不扎实**：关键结论、数字和日期，能不能顺着 `sources` 回到 `01-raw/` 原文找到对应依据？
2. **确定性标清没有**：AI 跨篇归纳出来的推论（`[inferred]`）和不同来源的冲突（`[disputed]` / `> [!contradiction]`），有没有跟原文事实混在一起写？
3. **双链有没有交代原因**：正文里和文末的相关链接，能不能让人一眼看出**为什么关联、值不值得点进去**？如果只是光秃秃堆了一排链接，直接让 AI 补上关联说明或删掉弱链接。

### 审核看板三视图

打开根目录的 [review-board.base](review-board.base)，可以在三个视图之间来回切：

- **未核验**：列出所有 `reviewed == false` 的页面，看完没问题打个勾就会自动移出。
- **含矛盾**：集中展示带 `"矛盾"` 标签，或 `status == "superseded"` 的冲突与替代页面。
- **草稿/桩页**：筛出 `status` 为 `stub` 或 `draft` 的页面，方便回头补全。

> [!TIP]
> 孤立页统计没有放进看板里，以 `python3 scripts/verify_wiki.py` 的终端输出为准。

### 页面阅读标记速查

**句级来源标签（跟在句尾）**

| 标记 | 含义 | 审阅重点 |
| :-- | :-- | :-- |
| `[extracted]` | 原文提取：直接出自 `01-raw/` 的事实、数据或观点 | 可顺着 `sources` 核对原稿 |
| `[inferred]` | 综合推论：AI 结合上下文或跨来源归纳出来的结论 | 看看推理靠不靠谱，有没有过度外推 |
| `[ambiguous]` | 存疑 / 缺口：原文说得模糊，或者缺少关键细节 | 留作后续补资料或人工核查的线索 |
| `[disputed]` | 存在争议：不同来源给出了冲突说法或反方观点 | 结合两边依据自己判断，AI 不代裁决 |

**章节覆盖度与状态标注**

- `[coverage: high]` / `[coverage: medium]` / `[coverage: low]`：挂在小节标题后面，告诉你当前收集到的资料覆盖得够不够充分（`low` 说明缺口还多，以后可以接着补）。
- `> [!contradiction]`：把不同来源在事实或观点上的冲突并排摆出来，页面 `tags` 里也会同步加上 `"矛盾"`。
- `> **Status: Outdated (YYYY-MM-DD)**` / `> **Status: Disputed**`：旧结论被推翻或出现争议时贴在原处，留住演变脉络，不直接删掉。

## 常用对话速查

这里没有绑定特定软件的斜杠命令。只要你用的本地 AI Agent 支持读取项目规则、读写本地文件并执行 Python 命令，像平时聊天那样提需求即可，AI 会对照根目录的 [AGENTS.md](AGENTS.md) 路由表选择对应工作流。

> [!TIP]
> 不同 Agent 客户端自动加载 `AGENTS.md` 的行为会随版本和配置变化（例如 Claude Code 部分版本支持读取 `AGENTS.md`，也受现有 `CLAUDE.md` 与配置影响）。首次使用时先确认 Agent 已读过根目录 `AGENTS.md`；如果你打算在本地额外放一份 `CLAUDE.md` 指向 `AGENTS.md`，请把 `CLAUDE.md` 写进 `.git/info/exclude`，避免误提交到公共仓库。

| 场景 | 可以直接这么说 | AI 会做什么、边界在哪 |
| :-- | :-- | :-- |
| **单篇 / 批量入库** | 「把 `00-inbox/` 里刚存的那篇文章入库」或「先扫一遍 `00-inbox/` 列出待入库清单」 | 预检并归档原稿，先汇报要点和拟改页面清单，**等你确认后**才写 `02-wiki/` 并做校验，最后列出待核验页面提醒你去 `review-board.base` 打勾确认；干货不足可以走 `no material` 跳过建页 |
| **提问、沉淀与定稿** | 「结合库内资料对比 A 和 B 的差异」「把刚才的对比沉淀成一页」「把 `[[综述_xxx]]` 定稿归档」 | 问库内主题时自动触发（闲聊或聊仓库配置不触发）；每次提问都会记 `log.md` 并跑结构校验；回写新页和定稿为 `archived` 都必须先问过你，落盘后会列出待核验页面提醒你去 `review-board.base` 确认（纯问答不触发） |
| **健康体检** | 「给知识库做一次全面体检（lint）」 | **只有你明确提出来才会跑**（建议每入库 5 篇左右做一次，绝不自启）；跑完三条校验脚本，机械小错直接修，可疑事实只报告，判断类问题列清单等你拍板 |
| **改名 / 合并 / 拆分（`migrate`）** | 「把 `[[概念_旧名]]` 改名为 `[[概念_新名]]`」或「帮我评估这两个重复页怎么合并」 | 页面改身份一律单独立项、等你确认再动，先排查是否波及 `01-raw/` 引用，优先用 Obsidian CLI 同步改双链，所有改动页统一重置 `reviewed: false` |
| **交付成品** | 「基于 `02-wiki/` 里关于某主题的页面，生成一份实战手册放到 `03-outputs/`」 | 只有你明确要求时才会往 `03-outputs/` 落盘，默认按日期快照保护 |

> [!TIP]
> **提高触发稳定性的小习惯**：日常用自然语言即可；但在长对话里，或意图容易与普通闲聊混淆时，顺手带上工作流关键词会更稳——例如查库带「查库 / `query`」、落盘成品带「`output` / `03-outputs/`」、触发操作带 `ingest` / `lint` / `migrate`；若只是在 `00-inbox/` 润色草稿，补一句「先不入库」即可避免提前归档。

## 本地校验与排障

本仓库的业务逻辑和知识整理全由 AI 按 `.agents/` 里的 Markdown 工作流执行，`scripts/` 下的代码只负责校验 AI 有没有乱写、有没有破坏账本，以及通过可选的 `wiki_qmd.py` 帮 AI 搜得更准。

三条核心校验脚本全用 Python 3.10+ 标准库写成，不装第三方包，也都支持 `--root` 指定仓库根目录：

```bash
# 首次克隆初始化本地基础记录文件（不覆盖已有文件）并做全库校验
python3 scripts/verify_wiki.py --init

# 结构合法性的最终判定入口：检查结构、Frontmatter、双链/嵌入、SHA256、索引、文件名唯一与日志对账
# 有 FAIL 退出码 1，收尾前必须 0 FAIL
python3 scripts/verify_wiki.py

# 按候选项阈值筛查正文数字（4 位及以上、小数、千分位或 K/M/B/% 单位）、ISO 日期与达标长度的直接引文
# 只报告不改文件，支持传具体路径；对空 sources 的 overview / archived 页跳过校验
python3 scripts/check_evidence.py

# 对照 .agents/style.md 检查机械排版规范（只报告不改文件，可传具体路径或 --include-outputs）
python3 scripts/check_style.py
```

> [!IMPORTANT]
> - `check_evidence.py` 和 `check_style.py` 跑完后**退出码恒为 `0`**，有没有待核查项要看终端打印的摘要，不能只看退出码。
> - `check_evidence.py` 是**基于阈值的机械候选筛查**（例如短小整数或短引号不会进入候选），用于辅助发现编造数字和失真引文，不能替代人工阅读核对；页面结构与 `sources` 必填约束统一以 `verify_wiki.py` 为准。

**常见报错速查**

- **`verify_wiki.py` 报 `01-raw/` SHA256 不匹配**：多半是已归档的原文被不小心改过了（比如在 Obsidian 里误删了几个字）。先撤销那次编辑把原稿还原；如果确实发现原文有错，别改 `01-raw/`，在对应的 `02-wiki/` 页面里加一条勘误说明。
- **`verify_wiki.py` 报 `01-raw/` 里有未登记文件**：通常是直接把文件拖进了 `01-raw/`。把它挪回 `00-inbox/`，再让 AI 走一遍标准入库流程就行。
- **Windows 敲 `python` 弹出微软商店或提示找不到**：改用 `py -3 scripts/verify_wiki.py`，或者去系统「应用执行别名」里把 `python.exe` 和 `python3.exe` 的应用安装程序别名关掉。
- **`verify_wiki.py --init` 没恢复旧设备的历史登记**：`--init` 只在缺少记录文件时生成空模板，不会扫描已有 `01-raw/` 来重建 manifest。换设备时记得把 `01-raw/.manifest.json` 一起带过去。

## 软件配置

### Obsidian 基础必填

跑通基本流程只要配好这 3 项（和 `README.md` 里的快速配置完全一致）：

1. **统一附件路径**：「设置 → 文件与链接 → 附件默认存放路径」设为 `01-raw/assets/images`。
2. **自动更新内部链接**：「设置 → 文件与链接」打开「始终更新内部链接」，这样把文件移进 `01-raw/` 或改名时不容易断链。
3. **开启核心插件**：「设置 → 核心插件」打开 **Bases** 和 **属性（Properties / 英文界面为 Properties view）**。页面模板已经收进 AI 专用的 `.agents/templates.md`，如果之前开过核心插件 **模板（Templates）**，可以关掉。

### Obsidian 进阶配置

下面 3 项按你的习惯和同步方式选配：

1. **开启 Obsidian CLI**：「设置 → 命令行界面」开启并注册 CLI，让 AI 在 Obsidian 运行时优先用 `obsidian move/rename` 维护双链。
2. **绑定图片下载快捷键**：「设置 → 快捷键」搜「下载当前文件附件」（`editor:download-attachments`），建议绑成 `Cmd+Shift+D` / `Ctrl+Shift+D`，剪藏完网页按一下就能把远程图片落到 `01-raw/assets/images/`。
3. **Obsidian Sync 同步边界（若使用）**：点目录和点文件默认不会同步，在「设置 → 同步 → 已排除的文件夹」里多排除一个 `scripts/` 就够了。`01-raw/` 正文、`02-wiki/`、`03-outputs/` 和 `review-board.base` 会正常同步，但 **`01-raw/.manifest.json` 不会随 Obsidian Sync 同步**——换机或双端维护时，请用私有仓库或网盘另行同步这个文件（已有原文的新设备不能靠 `--init` 生成空 manifest 来恢复历史登记）。
4. **内置官方 Obsidian 技能与同步更新**：仓库的 `.agents/skills/` 目录已直接收录官方 [`obsidianmd/obsidian-skills`](https://github.com/obsidianmd/obsidian-skills) 技能集，涵盖 [`obsidian-cli`](.agents/skills/obsidian-cli/SKILL.md)、[`obsidian-bases`](.agents/skills/obsidian-bases/SKILL.md)、[`obsidian-markdown`](.agents/skills/obsidian-markdown/SKILL.md)、[`defuddle`](.agents/skills/defuddle/SKILL.md)、[`json-canvas`](.agents/skills/json-canvas/SKILL.md)、[`obsidian-headless`](.agents/skills/obsidian-headless/SKILL.md) 与 [`knap`](.agents/skills/knap/SKILL.md)（按原 MIT 许可保留，详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)）。这些技能对应 Obsidian 官方语法和命令行能力，建议随 Obsidian 版本升级定期从上游同步更新，避免本地说明滞后。

### Web Clipper 采集建议

- **保存位置**：设成 `00-inbox/`（默认被 `.gitignore` 忽略，本地流转）。
- **保留默认属性，先不细打标签**：导出的原生 Frontmatter 保持原样，`tags` 留空或者只写 `clippings`。不要在剪藏时硬套领域标签，主题标签统一交给 AI 在入库编译时整理。
- **不想切浏览器时直接发链接**：把网页 URL 发给 AI，让它调用内置的 [`defuddle`](.agents/skills/defuddle/SKILL.md) 技能抓一份干净的 Markdown 放进 `00-inbox/`（本机需按需安装 `defuddle` CLI 工具，技能更新方式见上节）。

<details>
<summary>展开查看：B 站 / YouTube 字幕提取模板参考（本机实践）</summary>

下面是一份精简模板配置参考（不含 API 密钥，供参考）：

- **共同设置**：创建新笔记，名称填 `{{title}}`，位置填 `00-inbox`，保管库选「最近使用」（写入前确认最近打开的保管库是 `wiki-wiki`）。属性配两条：`source: {{url}}` 和 `created: {{date}}`。
- **通用剪藏模板**：不设触发器，正文填 `{{content}}`。
- **视频字幕模板**：触发器填 `https://www.bilibili.com/video/` 和 `https://www.youtube.com/`，正文填入下面的解释器提示词。
- **解释器设置**：开启解释器并打开自动运行（配一个支持长文本的轻量模型即可，上下文保持默认的 `{{fullHtml}}` 占位符）。**隐私提醒：打开自动运行会把当前页面的上下文发给所选模型服务商，按需开关。**

视频字幕模板正文提示词：

```text
{{"请提取当前页面中的视频字幕文本，为其补充准确的中文标点符号（逗号、句号、问号等），并根据语义合理分段。要求：严格保留原意和所有细节，不要总结，不要遗漏内容，直接输出整理后的正文。"}}
```

</details>

<details>
<summary>展开查看：在文件树中隐藏工程目录、英文文档和许可文件（无需插件）</summary>

下面的 CSS 只隐藏文件树里的 `scripts/` 和根目录下的四个文件。搜索、链接和同步设置保持不变。要让这些文件继续同步，保留原文件名和原有同步范围。无扩展名的 `LICENSE` 需要在「设置 → 同步」中开启「同步所有其他类型」。

在「设置 → 外观 → CSS 代码片段」中打开片段文件夹，新建或更新 `hide-scripts.css`，保存后刷新列表并启用。需要临时查看这些文件时，关闭该片段即可。

```css
.tree-item:has(> .nav-folder-title[data-path="scripts"]),
.nav-folder:has(> .nav-folder-title[data-path="scripts"]),
.tree-item:has(> .nav-file-title[data-path="README.en.md"]),
.tree-item:has(> .nav-file-title[data-path="user-guide.en.md"]),
.tree-item:has(> .nav-file-title[data-path="LICENSE"]),
.tree-item:has(> .nav-file-title[data-path="THIRD_PARTY_NOTICES.md"]) {
  display: none !important;
}
```

如果还想从搜索和关系图谱中排除 `scripts/`，可在「设置 → 文件与链接 → 已排除的文件」中添加 `scripts/`。这也会降低它在快速切换和链接补全中的排序。

</details>

## 可选增强

### Galaxy View 3D 星云

想直观浏览整个知识图谱又不想装一堆插件，可以配一个社区插件 **Galaxy View**（市场 ID：`galaxy-view`，仓库：[Longwind1984/galaxy-view](https://github.com/Longwind1984/galaxy-view)）。在「设置 → 第三方插件」里搜名字安装，或者开了 Obsidian CLI 后直接跑 `obsidian plugin:install id=galaxy-view enable` 一步装完并启用。

快捷键可以把 `Cmd+G` / `Ctrl+G` 改绑给 `galaxy-view:open`，原生局部关系图（`graph:open-local`）照旧留着做日常复盘。在过滤面板里隐藏 `00-inbox / 01-raw / 03-outputs / 库根目录`，画面就会聚焦在 `02-wiki/` 上。

下面是一套参考节点配色（可以直接从 `.obsidian/graph.json` 的 `colorGroups` 导入）：

| 规则 / 页面类型 | 过滤表达式 | 节点颜色 |
| :-- | :-- | :-- |
| 冲突 / 争议提醒 | `tag:#矛盾` | 警示红 `#ef4444` |
| `overview`（综述） | `path:"02-wiki/01-overview/"` | 玫瑰粉 `#ec4899` |
| `concept`（概念） | `path:"02-wiki/02-concepts/"` | 紫 `#8b5cf6` |
| `entity`（实体） | `path:"02-wiki/03-entities/"` | 绿 `#10b981` |
| `comparison`（比较） | `path:"02-wiki/04-comparisons/"` | 琥珀黄 `#f59e0b` |
| `source`（来源） | `path:"02-wiki/05-sources/"` | 蓝 `#3b82f6` |

### 原生 Canvas 白板

不需要装第三方插件。需要画高密度的专题知识地图时，直接让 AI 按内置的 [`json-canvas`](.agents/skills/json-canvas/SKILL.md) 技能在 `03-outputs/` 里生成 `.canvas` 文件即可（源自官方 [`obsidianmd/obsidian-skills`](https://github.com/obsidianmd/obsidian-skills)，同步方式见上文）。

### QMD 本地语义检索

等知识库页面越攒越多、光靠 `index.md` 和关键词偶尔搜不到意译表达时，可以按需启用项目隔离的 `@tobilu/qmd@2.9.0`，补充**离线中文 / 多语言语义召回**。不启用也完全不影响使用，日常工作流会自动输出 `[qmd:skip]` 跳过。

- **环境与平台边界**：需要 **Node.js ≥ 22**（推荐 Node 22 / 24 LTS）和 `npm`。所有依赖、配置、SQLite 索引和本地 GGUF 模型都锁在 `.qmd/` 目录里，不会碰你的全局环境。可选向量检索支持 macOS（x64 / arm64）、Linux 和 Windows **x64**（上游 `sqlite-vec@0.1.9` 暂未提供 Windows ARM64 原生向量扩展）；仓库必须放在本地磁盘，不支持 UNC 网络共享路径。当前 CI 在 Linux 与 Windows 上验证了 QMD 安装、索引与 BM25 检索，macOS 已在本机实测；CI 不下载大模型，完整 GGUF 向量推理需按本机环境实测。
- **下载来源与免模型模式边界**：`setup` 会从 Hugging Face 下载三套 GGUF 模型，连同依赖一共约占 **3 GB** 空间，执行前要确认本机能连上 Hugging Face。如果只想先用亚秒级的 BM25 关键词检索、暂时不下模型，可以跑 `python3 scripts/wiki_qmd.py setup --skip-pull --skip-embed`——注意这是**当次安装选项**而非持久免模型模式，后续仅做 BM25 同步时要显式运行 `python3 scripts/wiki_qmd.py sync --no-embed`（直接跑 `sync` 仍会尝试向量嵌入）。另外，`vsearch` 首次冷启动需要加载本地模型，纯 CPU 环境下大概要等 **50–60 秒**。
- **默认检索范围**：不用起后台常驻进程。默认只搜 `wiki` 集合（已排除 `index.md` 和 `log.md`）；`-c raw` 覆盖 `01-raw/YYYY/MM/*.md`、`01-raw/YYYY/*.md` 及历史顶层 `01-raw/*.md`（不含 PDF，排除 `01-raw/assets/` 与非法子目录），`-c all` 合并搜索两者。已安装 `.qmd/` 的老仓库升级后若触发 `stale_config`，运行一次 `python3 scripts/wiki_qmd.py sync`（仅用 BM25 时加 `--no-embed`）即可刷新配置。

```bash
# 1. 初始化项目隔离安装并构建向量索引
python3 scripts/wiki_qmd.py setup

# 2. 查看状态、文档数与待嵌入计数（支持 --json）
python3 scripts/wiki_qmd.py status

# 3. 增量同步索引与向量（未安装时自动跳过并退出 0；仅用 BM25 时追加 --no-embed）
python3 scripts/wiki_qmd.py sync

# 4. 语义检索（默认仅搜 wiki；加 -c raw / -c all 可搜归档 Markdown 或全量）
python3 scripts/wiki_qmd.py vsearch "知识库如何持续沉淀结论"

# 5. 混合重排检索（按需使用）与 BM25 关键词检索
python3 scripts/wiki_qmd.py query "持久化知识库和临时检索的本质区别"
python3 scripts/wiki_qmd.py search "LLM Wiki"
```

<details>
<summary>展开查看：卸载本地 QMD（释放约 3 GB 空间，不影响 01-raw/ 与 02-wiki/）</summary>

卸载只会删掉 `.qmd/` 里的依赖、本地模型、索引和配置，不动你的任何原稿和笔记；以后想重新打开，再跑一遍 `setup` 就行。

macOS / Linux：

```bash
rm -rf .qmd
```

Windows PowerShell：

```powershell
Remove-Item -LiteralPath '.qmd' -Recurse -Force
```

</details>

<details>
<summary>展开查看：QMD 同步边界与常见排障</summary>

- **什么时候要手动 `sync`**：日常入库、迁移页面，以及提问后沉淀出新页时，AI 会在校验记账后自动增量同步索引；但如果是做完体检、定稿归档，或者你自己在 Obsidian 里直接改了页面，`status` 显示 `ready` 并不代表索引已经跟上磁盘上的最新正文，记得手动补跑一次 `python3 scripts/wiki_qmd.py sync`（BM25 模式传 `--no-embed`）。
- **缺向量与缺模型怎么补**：如果还没建过向量索引（例如之前用了 `--skip-embed`），直接跑 `vsearch` 或 `query` 会因为前置状态检查发现无向量而提示先运行 `setup` 或 `sync`（`--allow-download` 不会绕过无向量检查）。只有在向量已就绪、但本地缺失某个 `.gguf` 模型文件时，按提示加上 `--allow-download` 即可补齐；也可以跑 `python3 scripts/wiki_qmd.py status --json` 查看 `missing_vsearch_models` 和 `missing_query_models`。
- **原生模块编译失败（macOS / Windows）**：如果 `setup` 提示 `better-sqlite3` 找不到预编译包，macOS 先装 Xcode Command Line Tools（`xcode-select --install`）；Windows（x64）优先切到 Node 22 / 24 LTS 用现成预编译包，只有日志明确报原生编译失败时再装 Visual Studio C++ 构建工具。换电脑或删掉 `.qmd/` 后，重跑 `setup` 就能重建。

</details>

### IDE 目录图标

<details>
<summary>展开查看：VS Code / AI IDE 目录图标配置（Material Icon Theme）</summary>

如果你在 VS Code 或基于它内核的 AI IDE 里打开仓库，装上 **Material Icon Theme**（`PKief.material-icon-theme`）后，把下面这段写进项目根目录的 `.vscode/settings.json`（已被 `.gitignore` 忽略），编号目录和 `.qmd` 就会显示对应的语义图标：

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

## 附录

### AI 规则维护入口

平时整理知识时，AI 严禁擅自改动规则和脚本。以后你自己想调整 AI 的写法、模板或流程，直接改对应的文件就行：

- **改操作步骤与确认门禁** → `.agents/workflows/`（`ingest.md` / `query.md` / `lint.md` / `migrate.md` / `outputs.md`）
- **改五类页面结构骨架** → `.agents/templates.md`
- **改正文排版约定** → `.agents/style.md`
- **改常驻路由与硬规则** → [AGENTS.md](AGENTS.md)
- **改字段枚举或校验契约** → 同步检查 `scripts/wiki_common.py`（全仓字段枚举和正则都在这里统一维护）

### 从旧版 Vault 迁移

<details>
<summary>展开查看：旧版 Vault 安全迁移步骤</summary>

如果你手上还有早期未编号目录（`inbox / raw / wiki / outputs`）或曾把知识文件纳入 Git 跟踪的旧克隆，**不要直接在原目录里 `git pull`**，以免框架隔离提交删掉工作区中曾被跟踪的文件。按下面 5 步安全迁移，并保留旧库直到验收完成：

1. **完整备份旧 Vault**：把旧目录整份备份到安全位置，确认包含隐藏记录文件（`raw/.manifest.json` / `01-raw/.manifest.json`）、图片附件和未跟踪的个人笔记。
2. **独立克隆新框架**：在新路径单独克隆本仓库，执行 `python3 scripts/verify_wiki.py --init` 确认空骨架正常。
3. **从备份迁入内容并转换记录文件（保留原稿、SHA256 与日志时序）**：
   - 已编号旧克隆：从备份把 `00-inbox/`、`01-raw/`（含 `.manifest.json` 与 `assets/images/`）、`02-wiki/`（含 `index.md`、`log.md`）、`03-outputs/` 按同名目录原样复制，跳过下列 `raw/` → `01-raw/` 前缀转换；以下各条仅适用于未编号旧库：
   - 旧 `inbox/` → 新 `00-inbox/`；旧 `outputs/` → 新 `03-outputs/`；
   - 旧 `raw/` 中已在 manifest 登记的原稿及 `assets/images/` → 新 `01-raw/`（原稿内容保持原样不变；未登记原稿放进 `00-inbox/` 重新入库）；
   - 旧 `wiki/` 中的五类页面 → 对应的 `02-wiki/{01-overview,02-concepts,03-entities,04-comparisons,05-sources}/`，并把各页 Frontmatter 中的 `sources:` 前缀从 `raw/` 更新为 `01-raw/`；
   - 迁入 `01-raw/.manifest.json`：把 `source_path` 前缀从 `raw/` 更新为 `01-raw/`，同时把 `pages_created` / `pages_updated` 中的旧 `wiki/` 路径同步更新为 `02-wiki/{01-overview,02-concepts,03-entities,04-comparisons,05-sources}/`，保留既有 SHA256 哈希；
   - 迁入 `02-wiki/log.md`：保留原有时间顺序，把日志中所有原文路径（`- Raw:` 行、`ingest` 标题行与 `no material:` 之后）的前缀从 `raw/` 更新为 `01-raw/`；
   - 迁入 `02-wiki/index.md`：按新框架固定顺序将五个二级标题及所属条目重排为 `## 综述`、`## 概念`、`## 实体`、`## 比较`、`## 来源`。
4. **更新客户端设置**：在 Obsidian 中把附件路径改为 `01-raw/assets/images`，在 Web Clipper 中把保存位置改为 `00-inbox`，若使用关系图谱或 Galaxy View，同步更新 `path:` 分组。
5. **验收并重建 QMD**：运行 `python3 scripts/verify_wiki.py` 确认 `fail=0`，再核对 `01-raw/` 归档原稿数与 manifest 条目数一致、五类页面总数与旧库一致（空骨架本身也能 `fail=0`，通过校验不代表内容已全部迁入）；如启用了 QMD，在新 Vault 中运行 `python3 scripts/wiki_qmd.py setup` 重建索引。确认一切无误后再清理旧备份。

</details>

### 设计来源与参考仓库

本仓库从 Andrej Karpathy 的 [LLM Wiki 原始构想](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) 出发，参考并改造了三个社区实践仓库里互不冲突的工程做法：

- **[josephmqiu/karpathy-llm-wiki-template](https://github.com/josephmqiu/karpathy-llm-wiki-template)**：借鉴了精简常驻入口 + 路由表 + 独立工作流的分层方式、`01-raw/.manifest.json` 清单、`migrate` 身份变更隔离和 MOC 综述沉淀；没有沿用其大型 Bash 校验脚本、`kill-switch` / `autoresearch` 以及工具私有绑定，而是改用纯 Python 标准库（`scripts/wiki_common.py` 单一来源）和跨客户端通用的 `AGENTS.md` + `.agents/`。
- **[shannhk/llm-wikid](https://github.com/shannhk/llm-wikid)**：借鉴了人工核验门禁（AI 写入一律 `reviewed: false`）、分类型模板和审核看板集中审阅；舍弃了 Templater 语法与非官方的 `file.frontmatter.*` 表达式，把五类模板收进 AI 专用的 `.agents/templates.md`，并按官方 `obsidian-bases` 规范重写了 `review-board.base`。
- **[Astro-Han/karpathy-llm-wiki](https://github.com/Astro-Han/karpathy-llm-wiki)**：借鉴并改编了机械证据核查 `check_evidence.py`（原作者版权与 MIT 许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)），以及先定位再动笔、句级来源与覆盖度标签、`Status: Outdated / Disputed` 脉络保留、`no material` 止损和单源收尾边界；改造了 `check_evidence.py` 适配 YAML `sources:`，剥离 Frontmatter / 译文块 / 双链壳，补上了中文引号与阈值规则，并把 `.pdf` 分流为人工核查项。
