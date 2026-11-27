# 写后快速自动检查

> 触发：`.claude/settings.json` 的 `PostToolUse`（`Write|Edit|MultiEdit`）→ `project_linter.py`。
> 定位：快速提示，不阻断编辑；不替代 Apply/Archive 的验证门禁。

## invariant-check（分层不变量）

- 规则来源：`tests/test_architecture.py`（仓库机械门禁）。
- 当前检查：
  - `domain/` 下的 Python 文件只允许标准库（`__future__`/`typing`/`dataclasses`/`enum`/`json`/`re`）。
  - `server.py` 为 ≤60 行薄 shim、不含 `@app.`、只 import `bootstrap`（`server_auto.py`/`server_v3.py` 仅设置端口/Profile 后委托 `server.py`）。
- 失败处理：确认是否破坏了分层；修复后重新运行。业务规则（引用、兜底、阈值等）不在本检查内。
- 手动运行：`python docs/harness/linters/invariant-check.py`

## spec-sync-check（Spec/证据一致性）

- 对 `docs/specs/active/` 下每个 feature 提示：
  - 是否缺 `spec.md`；
  - `tasks.md` 是否存在；
  - spec `status: implemented|completed` 时 `verify-report.md` 是否缺失或为空。
- 默认 warning-only，不重阻断。
- 手动运行：`python docs/harness/linters/spec-sync-check.py`

## 写作后自检清单

- [ ] 改动是否落在正确的层（domain / application / infra / api / web / optimization）？
- [ ] 是否新增了未经确认的业务规则假设？如是，标注 `<!-- TODO: 待确认 -->` 并回问。
- [ ] 涉及数据表/接口/事件时，是否同步更新 `docs/knowledge/` 对应叶子文件？
- [ ] 有 feature 在 `docs/specs/active/` 时，`tasks.md` 与 `verify-report.md` 是否仍需更新？
