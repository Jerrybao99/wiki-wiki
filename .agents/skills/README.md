# Skills 目录归属说明

为兼容主流编码 Agent 客户端对 `.agents/skills/<skill-name>/SKILL.md` 的一级自动发现，本目录下所有技能均保持一级平铺，不额外嵌套上游仓库目录。

## 上游内置技能

以下 7 个目录原样打包自 [`obsidianmd/obsidian-skills`](https://github.com/obsidianmd/obsidian-skills)（commit `43d0e1f`，MIT 许可，许可与归属见 [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md)），同步上游时可整目录覆盖更新：

- `defuddle/`
- `json-canvas/`
- `knap/`
- `obsidian-bases/`
- `obsidian-cli/`
- `obsidian-headless/`
- `obsidian-markdown/`

## 自定义与本地技能

新增自有技能时，直接按 `.agents/skills/<skill-name>/SKILL.md` 平铺放置，尽量避免改动上述 7 个上游目录。若仅为本机使用、不打算提交到公共仓库，可将对应目录路径写入 `.git/info/exclude`。
