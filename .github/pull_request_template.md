## 变更说明 / Summary

<!-- 用 2–3 句话说明：改了什么、为什么这样改、解决了什么问题 -->
<!-- Briefly describe what changed, why, and what problem it solves. -->

## 变更类型 / Type of Change

- [ ] 缺陷修复 / Bug fix
- [ ] 新功能 / New feature
- [ ] 文档更新 / Documentation update
- [ ] 重构或代码整理（不改变外部行为）/ Refactor (no behavior change)
- [ ] CI、构建或仓库配置 / CI, build, or repo config
- [ ] 破坏性变更（请在上方说明迁移方式）/ Breaking change (describe migration above)

## 关联 Issue / Related Issues

<!-- 如适用，使用关键字自动关联并关闭 Issue，例如：Closes #123 -->
<!-- Link related issues with keywords if applicable, e.g., Closes #123. -->

- Closes #

## 测试与验证 / Testing & Verification

<!-- 说明本地验证的命令、平台（macOS / Linux / Windows）或边界场景；如涉及界面或图片资源改动，可附截图 -->
<!-- List commands run, tested OS/Python environments, and edge cases; attach screenshots for UI or asset changes. -->

- 运行命令 / Commands:
- 测试环境 / Environment:

## 提交前自查 / Checklist

- [ ] 已检查 `git status` 与 `git diff`，未夹带 `00-inbox/`、`01-raw/`、`02-wiki/`、`03-outputs/`、`.obsidian/` 或 `.qmd/` 等个人数据 / Checked `git status` & `git diff`; no personal data (`00-inbox/`, `01-raw/`, `02-wiki/`, `03-outputs/`, `.obsidian/`, `.qmd/`) included
- [ ] 改动聚焦单一主题，不包含无关的顺手修改 / Changes stay focused on a single topic without unrelated edits
- [ ] 涉及 `scripts/` 变更时，已补充或更新对应单元测试，并通过 `python3 -m unittest discover -s scripts/tests -p "test_*.py" -v` / Added or updated unit tests for `scripts/` changes, and `python3 -m unittest discover -s scripts/tests -p "test_*.py" -v` passes
- [ ] 已运行 `python3 scripts/verify_wiki.py` 确认校验无 FAIL / Verified `python3 scripts/verify_wiki.py` passes with 0 FAIL
- [ ] 涉及工作流、命令参数或规范变更时，已同步更新 `AGENTS.md`、`README.md`、`user-guide.md` 与 `user-guide.en.md` / Synced `AGENTS.md`, `README.md`, `user-guide.md`, and `user-guide.en.md` for workflow, CLI, or rule changes
