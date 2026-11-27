# 数据库使用规范

> 技术栈：SQLite（Python 标准库 `sqlite3`，`PRAGMA journal_mode=WAL`），无 ORM、无连接池框架
> 事实来源：`docs/knowledge/database/index.md`、`infra/sqlite_sessions.py`、`infra/sqlite_analytics.py`、`config/settings.py`
> 更新时间：2026-11-27

## 存储形态

- 两个独立 SQLite 库，路径由 `RAG_SESSION_DB`（默认 `var/db/sessions.db`）与 `RAG_EVAL_DB`
  （默认 `var/db/analytics.db`）配置，均可覆盖。
- `sessions.db`：`schema_version`、`sessions`、`messages`、`session_entities`、`turn_traces`。
- `analytics.db`：`eval_records`、`visit_records`。
- 无 MySQL/PostgreSQL 等外部数据库，无分库分表，无向量数据库；向量存文件快照（`var/index/`）。

## 表设计约定

- 内嵌 DDL（`_SCHEMA`）在 `infra/sqlite_sessions.py` / `infra/sqlite_analytics.py` 中维护。
- 时间字段统一 `TEXT`，格式 `YYYY-MM-DDTHH:MM:SS`。
- 未声明外键约束，表间关联由应用层写入逻辑维护（关联字段：`messages.session_id`、`turn_traces.session_id` 等）。
- 布尔以 `INTEGER` 0/1 存储（如 `needs_clarification`、`rewrite_failed`）。
- 枚举以 `TEXT` 存储并在注释/代码枚举中列出取值（`role`、`intent`、`kind`、`channel` 等），新增取值需同步文档与代码枚举。

## 索引约定

- 主键 + 必要普通索引；现有索引命名以 `idx_` 前缀（如 `idx_sessions_updated`、`idx_messages_turn`、`idx_eval_ts`、`idx_visit_kind`）。
- WHERE / ORDER BY 高频字段（`updated_at.`、`session_id`+`turn_id`、`ts`、`kind`）需有索引。
- 新增查询前确认执行计划，避免高频全表扫描。

## SQL 与参数化

- 通过标准库 `sqlite3` 执行 SQL，禁止拼接外部输入；使用参数占位符（`?`）。
- 无 ORM；SQL 集中在 `infra/` 持久化适配器中，应用层只经端口/仓储门面访问。

## 迁移与模式版本

- `migrate()` 使用 `INSERT OR IGNORE INTO schema_version(version, applied_at) VALUES (1, ...)` 标记模式版本。
- 新增结构变更时补充迁移分支并提升 `schema_version`，不得直接改动线上表结构而不留迁移路径。
- 启动迁移会清理 90 天前 `visit_records`。

## 数据保留（当前行为）

| 数据 | 保留策略 | 来源 |
| :--- | :--- | :--- |
| `visit_records` | 90 天 | `domain-model.md` BR-23 |
| `messages` | 180 天 | `domain-model.md` BR-24 |
| `turn_traces` | 30 天且最多最近 2000 条 | `domain-model.md` BR-24 |
| 会话 | 90 天无更新连同关联数据清理 | `domain-model.md` BR-24 |

## 并发

- SQLite WAL；写操作受数据库写锁与等待超时约束，写入串行化以降低并发写冲突。
- 勿在请求线程内长时间持有写事务；后台重建/摘要/评估经进程内线程池执行。
<!-- TODO: 待确认：写锁等待超时具体参数与管理位置 -->
