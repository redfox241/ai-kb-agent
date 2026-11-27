# API 接口清单

> 生成时间：2026-11-27
> 信息来源：代码扫描（准确性依赖注解完整性）
> 项目类型：Python FastAPI 服务（AI-KB 本地知识库 RAG）
> 接口总数：HTTP 业务路由 27 个（Thrift 0 个，gRPC 0 个，Dubbo 0 个）；另有 4 个 FastAPI 框架内置文档路由与 `/static` 静态挂载不计入业务接口；内部调用接口（CLI / 应用服务）19 个命令入口，见 [internal-api.md](./internal-api.md)。

## 说明

- 本项目为 FastAPI（Starlette）应用，所有对外接口均为 HTTP REST，返回 JSON；页面路由返回 HTML。
- 未发现 Thrift、gRPC、Dubbo 定义，均标记为 N/A。
- 全项目**无鉴权机制**（无 Token / Session 校验中间件、无 `Depends` 认证依赖）；服务默认仅绑定 `127.0.0.1`（`bootstrap.run_server`），定位为本地服务。
- 会话不是鉴权，而是多轮上下文：通过请求体 `session_id` 或 Cookie `kb_session_{port}` 维持。
- 路由装配入口：`api/app.py::create_app`；组合根：`bootstrap.py`。

## 服务与端口

| 端口 | Profile | 启动入口 | 用途 |
| :--- | :--- | :--- | :--- |
| 8000 | prod | `server.py` | 线上 |
| 8001 | experiment | `server_auto.py` | 自迭代试验 |
| 8002 | test | `server_v3.py` | 人工测试 |

三个入口共用 `bootstrap.py` 的 `app`，仅 Profile / 端口 / 数据目录不同（`config/profiles.py`）。

## 模块索引

| 序号 | 模块 | 协议 | 接口数 | 详情文件 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | 问答（Ask） | HTTP REST | 4 | [qa-api.md](./qa-api.md) |
| 2 | OpenAI 兼容 | HTTP REST | 1 | [openai-api.md](./openai-api.md) |
| 3 | 会话管理（Sessions） | HTTP REST | 7 | [sessions-api.md](./sessions-api.md) |
| 4 | 评估与访问分析（Analytics） | HTTP REST | 5 | [analytics-api.md](./analytics-api.md) |
| 5 | 运维（Admin） | HTTP REST | 5 | [admin-api.md](./admin-api.md) |
| 6 | 页面（Pages / Static） | HTTP | 5 (+`/static/*`) | [pages-api.md](./pages-api.md) |
| 7 | 内部调用接口（CLI / 服务） | CLI / Python 服务 | 19 个命令 | [internal-api.md](./internal-api.md) |

## 路由总表

| 方法 | 路径 | 功能 | 需要鉴权 | 模块 |
| :--- | :--- | :--- | :--- | :--- |
| POST | `/ask` | 单轮问答（默认走多轮会话） | 否 | 问答 |
| POST | `/ask_smart` | 多轮问答（带改写） | 否 | 问答 |
| POST | `/ask_eval` | 多轮问答 + 即时多维评估 | 否 | 问答 |
| POST | `/ask_smart_disco` | 检索 + 话语分析 + 生成 | 否 | 问答 |
| POST | `/v1/chat/completions` | OpenAI Chat Completions 兼容 | 否 | OpenAI |
| GET | `/api/sessions/stats` | 会话统计 | 否 | 会话 |
| GET | `/api/sessions` | 会话列表 | 否 | 会话 |
| GET | `/api/sessions/{session_id}` | 会话详情（消息/实体/轨迹） | 否 | 会话 |
| DELETE | `/api/sessions/{session_id}` | 删除会话 | 否 | 会话 |
| POST | `/api/sessions/{session_id}/reset` | 重置会话上下文 | 否 | 会话 |
| PATCH | `/api/sessions/{session_id}` | 重命名会话 | 否 | 会话 |
| GET | `/api/sessions/{session_id}/export` | 导出会话为 Markdown | 否 | 会话 |
| GET | `/api/eval/stats` | 评估统计 | 否 | 分析 |
| GET | `/api/eval/history` | 评估历史 | 否 | 分析 |
| POST | `/api/track` | 页面访问埋点 | 否 | 分析 |
| GET | `/api/visits` | 访问记录列表 | 否 | 分析 |
| GET | `/api/visit/stats` | 访问统计 | 否 | 分析 |
| GET | `/health` | 健康检查 | 否 | 运维 |
| GET | `/index_report` | 索引报告 | 否 | 运维 |
| GET | `/reindex_status` | 重建进度 | 否 | 运维 |
| POST | `/reindex` | 触发全量重建 | 否 | 运维 |
| POST | `/reindex_partial` | 部分重建（当前等同全量） | 否 | 运维 |
| GET | `/` | 聊天式前端页面 | 否 | 页面 |
| GET | `/chat` | 聊天式前端页面 | 否 | 页面 |
| GET | `/single` | 单轮问答页面 | 否 | 页面 |
| GET | `/eval` | 多维评估页面 | 否 | 页面 |
| GET | `/analysis` | 分析展示页面 | 否 | 页面 |

框架内置路由（FastAPI 默认，不计入业务接口）：`GET /openapi.json`、`GET /docs`、`GET /docs/oauth2-redirect`、`GET /redoc`；静态挂载 `GET /static/*`（`StaticFiles`）。

## 全局约定

### 鉴权

无。所有接口均可匿名访问；服务监听 `127.0.0.1`。

### 会话与 Cookie

- 会话解析优先级：`new_session=true`（强制新建）> 显式 `session_id` > Cookie `kb_session_{port}` > 新建。`new_session` 用于绕过 HttpOnly Cookie 兜底（前端无法清除该 Cookie），新建后响应以新 sid 覆盖 Cookie。
- 例外：OpenAI 兼容口在未同时提供 `session_id` 且客户端自带 `history` 时不建立会话，直接按历史走单轮，此时 `new_session` 为 no-op。
- Web UI（`/chat`）的会话身份存 `sessionStorage`，按标签页隔离且不依赖 Cookie 兜底；浏览器重启后需从顶部会话下拉选择历史会话。
- 新增会话：当请求进入多轮路径且无有效 `session_id` / Cookie，或显式 `new_session=true` 时，服务端创建 `ses_<12位hex>` 会话。
- `session_id` 合法格式：`^[A-Za-z0-9_-]{1,64}$`（`domain`/`infra` 中 `SESSION_ID_RE`）。非法显式 `session_id` 会被静默忽略并回退到 Cookie / 新建会话。
- 响应会通过 `Set-Cookie: kb_session_{port}=<sid>; Max-Age=15552000; Path=/; SameSite=Lax; HttpOnly` 绑定会话（多轮路径下）。
- 三个端口 Cookie 名隔离：`kb_session_8000` / `kb_session_8001` / `kb_session_8002`。

### 多轮开关

`MULTITURN_ENABLED` 默认 `true`。当为 `true` 且请求体 `stateless != true` 时，`/ask`、`/ask_smart`、`/ask_eval` 均走多轮分支；`stateless: true` 才走单轮分支。`/ask_smart_disco` 始终无会话。

### 分页

列表接口普遍使用 `limit` / `offset`（整数）分页，并在响应中回显 `limit`、`offset`。

### 错误响应

1. 领域错误（`DomainError` 子类，经 `api/errors.py` 统一处理）：

```json
{ "detail": { "error": "<code>", "...": "detail 中的附加字段" } }
```

| 错误码 | HTTP | 触发场景 |
| :--- | :--- | :--- |
| `index_not_ready` | 503 | 索引未加载完成（`IndexService.current()` 抛错） |
| `model_unavailable` | 502 | LLM 生成失败 |
| `invalid_session` | 400 | 会话非法 |
| `session_not_found` | 404 | 会话不存在 |
| `validation_error` | 422 | 领域校验失败 |
| `budget_exceeded` | 429 | 预算超限 |
| `tool_permission_denied` | 403 | 工具权限拒绝 |
| `configuration_error` | 500 | 配置非法 |

2. 会话路由显式 404：`{"detail": {"error": "session_not_found"}}`。
3. OpenAI 兼容口 400：`{"detail": {"error": "invalid_messages", "detail": "messages 最后一条必须是 user"}}`。
4. FastAPI 请求体校验失败（422）：`{"detail": [{"loc": [...], "msg": "...", "type": "..."}]}`。

### 响应头

接入中间件为每个响应附加 `x-request-id`（沿用请求头 `x-request-id`，否则生成 16 位 hex）。

## 共享数据结构

以下结构被多个接口复用，详情文件直接引用。

### Source（来源）

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| title | string | 文档标题 |
| path | string | 文档路径（`doc_path`） |
| type | string | 知识块类型：`summary`（摘要）/ `detail`（正文） |

### Step（步骤轨迹）

由 `infra.TracePresenter.render_event` 渲染。

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| key | string | 步骤标识：`accept` / `resolve` / `bm25` / `semantic` / `rewrite` / `merge` / `expand` / `context` / `generate` / `cite` / `persist` / `clarify` |
| title | string | 中文标题（如“BM25 关键词检索”） |
| status | string | `ok` / `empty` / `skip` / `error` / `degraded` |
| icon | string | `✅` / `⚠️` / `⏭️` / `❌` / `•` |
| summary | string | 一句话摘要 |
| detail | string | 明细文本 |
| items | Array\<StepItem\> | 命中知识块 |
| ms | integer | 本步耗时（毫秒） |
| ops | Array\<string\> | 编排说明条目 |
| io | object | 输入/输出可视数据，结构 `{input,pending,result,output}`，每项为 `Array<{label,value,meta}>`；仅 `context` / `generate` 步骤有内容 |

#### StepItem

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| title | string | 文档标题 |
| path | string | 文档路径 |
| type | string | `summary` / `detail` |
| chunk_id | string | 知识块 ID |
| score | number \| null | 检索得分（扩展/上下文步骤为 null） |
| snippet | string | 正文前 200 字 |

### MemoryStats

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| turns_used | integer | 本次参与生成的历史轮数 |
| summary_used | boolean | 是否使用了会话摘要 |
| prompt_tokens | integer \| null | prompt 估算 token 数 |
| truncated | boolean | 上下文是否被预算截断 |

### CitationCheck

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| ok | boolean | 引用校验是否通过 |
| invalid | Array\<string\> | 非法引用编号 |
| missing | boolean | 是否缺少引用 |

### EvalResult（评估结果）

由 `optimization.utils.scorer.score_answer_multi` 产出；重试仍失败时整体为 `null`。

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| question | string | 被评估问题 |
| answer | string | 被评估答案 |
| total | number | 加权总分（0-10，保留 1 位小数） |
| dimensions | object | 维度映射，键为 `accuracy` / `relevance` / `completeness` / `clarity` / `sources`，值为 `EvalDimension` |
| reason | string | 总分理由 |
| strengths | Array\<string\> | 优点 |
| weaknesses | Array\<string\> | 不足 |
| suggestion | string | 改进建议 |

#### EvalDimension

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| key | string | `accuracy` / `relevance` / `completeness` / `clarity` / `sources` |
| name | string | 中文维度名 |
| score | number | 维度分（0-10；未给出为 0） |
| comment | string | 维度评语 |
| weight | number | 权重：accuracy 0.4、relevance 0.4、completeness 0.2、clarity 0.0、sources 0.0 |
| desc | string | 维度评分说明 |

### SessionState

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| session_id | string | 会话 ID |
| channel | integer | 渠道（即端口号） |
| title | string | 会话标题 |
| summary | string | 会话摘要 |
| summary_upto_turn | integer | 摘要覆盖到的轮次 |
| turn_count | integer | 总轮次 |
| created_at | string | 创建时间（`YYYY-MM-DDTHH:MM:SS`） |
| updated_at | string | 更新时间 |

### SessionSummary

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| session_id | string | 会话 ID |
| channel | integer | 渠道（端口） |
| title | string | 标题 |
| turn_count | integer | 轮次 |
| updated_at | string | 更新时间 |
| created_at | string | 创建时间 |

### 枚举

#### Intent（意图）

| 值 | 含义 |
| :--- | :--- |
| new_topic | 新话题 |
| follow_up | 追问 |
| correction | 纠正 |
| comparison | 对比 |
| clarification | 澄清 |
| meta | 元问题 |
| chitchat | 闲聊 |

#### StepStatus（步骤状态）

| 值 | 含义 |
| :--- | :--- |
| ok | 成功 |
| empty | 无结果 |
| skip | 跳过 |
| error | 失败 |
| degraded | 降级 |

#### IndexStatus（索引状态）

| 值 | 含义 |
| :--- | :--- |
| empty | 未加载 |
| building | 构建中 |
| ready | 就绪 |
| failed | 失败 |

#### ChunkKind（知识块类型）

| 值 | 含义 |
| :--- | :--- |
| summary | 摘要块 |
| detail | 正文块 |

#### AnswerMode

| 值 | 含义 |
| :--- | :--- |
| workflow | 确定性工作流（主链路） |
| assisted | 辅助模式 |
| agent | Agent 模式（未启用，调用抛 `model_unavailable`） |

## 索引建议（供 bootstrap 合并到 `docs/knowledge/index.md`）

- `docs/knowledge/api/index.md` — API 接口清单总览与模块索引
- 子文档：`qa-api.md`、`openai-api.md`、`sessions-api.md`、`analytics-api.md`、`admin-api.md`、`pages-api.md`、`internal-api.md`
