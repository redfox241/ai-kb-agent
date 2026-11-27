# Hooks 机制总览

本项目区分三类 Hook，职责不同，互不替代。

## 1. Runtime hooks（宿主运行时）

- **位置**：`.claude/settings.json` 的 `hooks` 字段，由 `project_hooks_cli.py` 合并（不覆盖用户条目）。
- **事件**：`PostToolUse`，matcher `Write|Edit|MultiEdit`。
- **动作**：编辑后调用 `scripts/project_linter.py` 依次运行
  - `--linter invariant-check` → `docs/harness/linters/invariant-check.py`（分层/入口 shim 不变量）
  - `--linter spec-sync-check` → `docs/harness/linters/spec-sync-check.py`（Spec/证据一致性，warning-only）
- **定位**：快速提示，不阻断编辑；真正的门禁在 Apply/Archive 的验证阶段。
- 说明见 [post-action.md](post-action.md)。

## 2. Workflow gates（工作流门禁）

- 由 `/helix:apply`、`/helix:archive` 在 `docs/specs/active/{feature}/verify-report.md` 执行并记录证据。
- Init 不创建 feature、tasks 或验证报告。

## 3. Review checklists（评审清单）

- [cr-checklist.md](cr-checklist.md)：代码规范、不变量、架构约束、tasks checkpoint、验证证据、finding 对账。
- Apply 内部执行 Standards 与 Spec 双轴评审。

## 维护

- runtime hooks 的权威定义来自插件 `hosts/<host>/project-hooks.json`，由工具合并生成；不要手工改写命令，
  团队自定义参数会被保留并由工具告警。
- 重新生成：`/helix:init`（或等价的后端 bootstrap 步骤）。
