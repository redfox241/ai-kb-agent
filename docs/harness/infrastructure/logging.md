# 日志规范

> 技术栈：Python 应用内 Trace + 访问日志（自研 `TraceEvent` + Request-Id 中间件 + SQLite 访问记录）
> 事实来源：`docs/knowledge/architecture.md`、`api/middleware.py`、`qa/trace.py`、`infra/trace_presenter.py`、`infra/sqlite_analytics.py`
> 更新时间：2026-11-27

## 日志与追踪现状

- **未发现专门的日志框架配置**（如 structlog / loguru / logging 配置），也未发现 Prometheus / Sentry 等 APM。
<!-- TODO: 待确认：标准 logging 的级别、Handler、输出目录（logs/ 目录存在但已被 .gitignore 排除） -->
- **请求追踪**：`api/middleware.py` 为每个响应附加 `x-request-id`（沿用入站头，否则生成 16 位 hex）。
- **业务 Trace**：`qa/trace.py` 的 `TraceEvent` 记录检索/生成各阶段耗时与输入输出，经 `infra/trace_presenter.py`
  渲染为前端 `Step` 轨迹；步骤状态 `ok`/`empty`/`skip`/`error`/`degraded`。
- **访问记录**：问答访问与页面访问写入 `visit_records`（`kind=query|page`），记录问题、入口、来源数、步骤数、耗时、
  状态与端口，用于统计与错误分析。

## 分类与去向

| 类别 | 用途 | 去向 | 级别/保留 |
| :--- | :--- | :--- | :--- |
| 业务轨迹（Trace） | 展示每轮检索/生成过程 | 响应内 `steps` + `turn_traces` 表 | 轨迹保留 30 天且最多最近 2000 条 |
| 访问日志 | 使用量/错误/延迟统计 | `visit_records` 表 | 90 天 |
| 错误信息 | 异常排查 | 领域错误映射 + 索引报告错误字段 | <!-- TODO: 待确认 --> |

## 日志格式与追踪

- 结构化字段优先；不拼接整个请求体或消息正文。
- 每轮问答携带 `turn_id`、`session_id`、`x-request-id`、`channel`（端口）作为定位键。
- 后台任务（索引重建、滚动摘要、后台评估）执行时显式传递会话/请求上下文，避免复用时串号。

## 禁止事项

- 禁止打印 `LLM_API_KEY`、访问令牌和未脱敏个人信息。
- 禁止用临时 `print` 代替既有 Trace/记录入口，调试输出不得遗留到生产链路。
- 高频循环避免逐条 INFO，按需采样或聚合。
- 生产默认关闭 DEBUG；异常不得泄露原始敏感请求。

## 验证

- 验证异常堆栈可定位、后台任务上下文正确、敏感字段脱敏、高频日志受限。
- 未知项（标准日志框架与保留策略）标为待确认，不虚构配置。
