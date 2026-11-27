# CR 检查清单

> 用于 `/helix:apply` 的 Standards / Spec 双轴评审与人工 CR。逐项确认，证据写入对应
> `docs/specs/active/{feature}/verify-report.md`。

## 代码规范

- [ ] 改动在正确的层：`domain` 仅标准库；应用层只依赖 `domain`；`infra` 只实现端口；`api` 不直接依赖 `infra` 具体实现（组合根除外）。
- [ ] 未新增根目录 `*.py`（仅允许 `server.py`/`server_auto.py`/`server_v3.py`/`bootstrap.py`/`version.py`）。
- [ ] `server*.py` 保持薄 shim（≤60 行、无 `@app.`、只 import `bootstrap`）。
- [ ] `optimization/` 未依赖 `api`/`bootstrap`/`server`/`web`。
- [ ] 无 `sys.path.insert` 等路径 hack。
- [ ] 不引入外部数据库/Redis/MQ/搜索引擎/容器化，除非 Spec 已确认（当前基线为无）。

## 不变量与架构约束

- [ ] 未把 `docs/knowledge/domain-model.md` 中“当前行为”当作不可变规约强加；如需固化，已在 `docs/harness/invariants/biz.md` 升级并经确认。
- [ ] 与 `docs/harness/architecture/index.md` 的强制约束一致（分层、组合根、旁路隔离、Prompt 版本化）。
- [ ] 数据/接口变更同步更新对应 knowledge 叶子（`database/`、`api/`、`domain-model.md`）。

## Tasks checkpoint

- [ ] `docs/specs/active/{feature}/tasks.md` 的已完成项与实际代码一致，未跳步。
- [ ] 每个任务有可核验的完成证据（命令、输出、文件）。

## 验证证据

- [ ] `make test`（pytest）通过；必要时 `make arch` 通过。
- [ ] 涉及接口/服务启动时，`/health` 探活或相应 e2e 冒烟通过（`make gate` / `make e2e`）。
- [ ] `verify-report.md` 记录命令与真实结果，非“应通过”式表述。
- [ ] 写后 linter（invariant-check / spec-sync-check）无未处理告警。

## Finding 对账

- [ ] 评审提出的问题逐条关闭或标注 `wont_fix` 并说明理由。
- [ ] 未为消除 finding 而擅自降低或改写既有规约；冲突已暴露并取得明确变更决定。
- [ ] 未归档需求使用 `bug-fix` 时，复用原 Apply 基线并保留历史证据。

## 提交与归档

- [ ] 提交/推送遵循当前命令的授权规则（未经请求不自动提交）。
- [ ] 归档前展示知识修改建议，并按用户确认的精确范围更新。
