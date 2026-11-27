# API 接口设计规范

> 技术栈：Python 3.14 + FastAPI（Starlette）+ Pydantic（DTO）+ uvicorn
> 事实来源：`docs/knowledge/api/index.md`、`api/schemas.py`、`api/errors.py`、`api/middleware.py`、`bootstrap.py`
> 更新时间：2026-11-27

## 响应格式

统一沿用现有 FastAPI 约定，不新增包装类：

- 成功：直接返回 JSON 对象/数组（Pydantic 模型）；页面路由返回 HTML。
- 领域错误：经 `api/errors.py` 统一转换为 `{"detail": {"error": "<code>", "...": "附加字段"}}`，HTTP 状态见下表。
- FastAPI 请求体校验失败：标准 422 `{"detail": [{"loc": [...], "msg": "...", "type": "..."}]}`。

| 错误码 | HTTP | 触发场景 |
| :--- | :--- | :--- |
| `index_not_ready` | 503 | 索引未加载完成 |
| `model_unavailable` | 502 | LLM 生成失败 |
| `invalid_session` | 400 | 会话非法 |
| `session_not_found` | 404 | 会话不存在 |
| `validation_error` | 422 | 领域校验失败 |
| `budget_exceeded` | 429 | 预算超限 |
| `tool_permission_denied` | 403 | 工具权限拒绝 |
| `configuration_error` | 500 | 配置非法 |

## 入参校验

- 使用 Pydantic `BaseModel` 定义请求/响应 DTO（`api/schemas.py`），FastAPI 自动校验并返回 422。
- 业务规则校验放在应用/领域层，由领域错误统一映射，不在路由内手写格式判断。
- `session_id` 合法格式 `^[A-Za-z0-9_-]{1,64}$`；非法显式值被静默忽略并回退 Cookie/新建会话（当前行为，见 `domain-model.md` BR-01）。

## 鉴权与访问控制

- **无鉴权**：无 Token/Session 校验中间件、无认证依赖；服务默认仅绑定 `127.0.0.1`，定位本地单租户。
- 会话不是鉴权，只承载多轮上下文（请求体 `session_id` 或 Cookie `kb_session_{port}`）。
- 新增对外暴露能力前需先确认是否引入鉴权与监听地址变更（待确认项）。

## 请求追踪

- 中间件为每个响应附加 `x-request-id`：沿用请求头 `x-request-id`，否则生成 16 位 hex。
- 新增路由沿用该中间件，不自行生成另一套请求标识。

## 分页

- 列表接口使用 `limit` / `offset`（整数）并在响应回显；新增列表接口遵循同一约定。
- 建议对 `limit` 设上限（当前走默认值，具体上限待确认）。

## 幂等性

现无统一幂等机制：无 Redis/分布式锁，写操作（会话创建、重建触发等）非幂等或依赖业务键。
新增写接口时按项目实际手段保证幂等（业务唯一 ID + 数据库唯一约束等），方案待确认：
<!-- TODO: 待确认：新增写接口的幂等实现方案（数据库唯一索引 / 业务键去重） -->

## 接口文档与版本

- FastAPI 自动暴露 `GET /openapi.json`、`GET /docs`、`GET /redoc`；不手写 Swagger 注解。
- 无统一 URL 版本前缀；仅 OpenAI 兼容口固定为 `/v1/chat/completions`（对外协议兼容契约）。
- 已上线接口不直接破坏入参/响应字段；需要不兼容变更时新增字段或新路由。

## HTTP 客户端规范

- 出站调用统一用 `httpx`，必须设置超时，不使用默认无超时配置。
- 现有默认：主 LLM `LLM_TIMEOUT=180s`；Ollama 端点 `http://localhost:11434/*`；本机回环追加 `NO_PROXY`（`infra/paths.py`）。
- 新增下游调用沿用既有客户端封装，避免在路由层直接发请求。
