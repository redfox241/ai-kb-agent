# HelixHarness 项目约束

> 本文件是 `docs/harness/` 的唯一索引。按“文件/目录 | 定位 | 加载时机”选择需要的叶子文件。
> 约束分“强制”（仓库机械门禁固化，见 `tests/test_architecture.py`）与“现状/待确认”两类，来源逐项标注。

## 全局约束摘要（最关键跨域约束）

以下 4 条由 `tests/test_architecture.py` 机械强制，任何需求实现都必须满足：

1. **四层单向依赖**：`domain`（仅标准库）→ 应用层（`qa`/`retrieval`/`ingestion`/`conversations`/`analytics` 只依赖 `domain`）
   → `infra`（只实现端口）→ `api`（不直接依赖 `infra` 具体实现）；`web` 无后端依赖。
2. **单一组合根**：根目录 `bootstrap.py` 是唯一同时装配四层的入口；`server*.py` 为 ≤60 行薄 shim，仅 import `bootstrap`。
3. **自优化旁路隔离**：`optimization/` 可用 `infra`/`analytics`，但禁止依赖 `api`/`bootstrap`/`server`/`ui`/`web`。
4. **Prompt 资产版本化**：`qa/prompts/` 下 Markdown 必须带 `version:` frontmatter。

> 业务规则（引用校验、无证据兜底、低分阈值等）当前仅为**现有行为**，尚未确认为不可变约束，见
> `invariants/biz.md`；新增需求不得把知识库中的行为描述直接当作硬规约。

## 叶子文件索引

| 文件/目录 | 定位 | 加载时机 |
| :--- | :--- | :--- |
| [invariants/biz.md](invariants/biz.md) | 业务不变量：已确认（当前为空）、当前行为参考、待确认候选 | 涉及业务规则取舍、需求边界、是否可改动既有行为时 |
| [architecture/index.md](architecture/index.md) | 架构约束：架构风格、模块/包结构与分层强约束、服务间通信、数据源、服务边界、技术栈版本 | 涉及分层、模块归属、新增依赖/端口/数据源、架构评审时 |
| [infrastructure/api.md](infrastructure/api.md) | API 设计规范：响应/错误码、DTO 校验、无鉴权边界、请求追踪、分页、幂等、超时 | 新增/修改 HTTP 接口、错误协议、出站调用时 |
| [infrastructure/database.md](infrastructure/database.md) | 数据库规范：SQLite 双库、表/索引约定、参数化 SQL、迁移、保留策略、并发 | 涉及表结构、索引、SQL、迁移、数据保留时 |
| [infrastructure/security.md](infrastructure/security.md) | 安全规范：本地单租户信任边界、密钥注入、输入校验、日志脱敏、依赖安全 | 涉及鉴权、密钥配置、外部输入、对外暴露时 |
| [infrastructure/logging.md](infrastructure/logging.md) | 日志规范：TraceEvent、Request-Id、访问记录、禁止事项 | 涉及日志、追踪、可观测性、排障时 |
| [linters/invariant-check.py](linters/invariant-check.py) | 分层不变量检查（Python 标准库；源自 `tests/test_architecture.py`） | 写后自动巡检（PostToolUse）、手动验证分层时 |
| [linters/spec-sync-check.py](linters/spec-sync-check.py) | Spec/evidence 一致性提醒（warning-only） | 写后自动巡检（PostToolUse）、Apply/Archive 前自检时 |

## 证据与门禁边界

- 运行期门禁由 `/helix:apply`、`/helix:archive` 在 `docs/specs/active/{feature}/verify-report.md` 中执行与记录；
  初始化不创建 feature 或验证报告。
- 写后自动检查通过 `.claude/settings.json` 的 `PostToolUse` hooks 调用上述两个 linter（见 `docs/hooks/index.md`）。
