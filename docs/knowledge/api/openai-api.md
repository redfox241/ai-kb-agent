# OpenAI 兼容模块 API 文档

> 协议：HTTP REST
> 基础路径：`/v1`
> 入口类：`api/routes/openai.py`（`router`）
> 运行时装配：`bootstrap.py::_build_ask_runtime`

---

## 接口列表

| 序号 | 路径 | 方法 | 功能 | 需要鉴权 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | /v1/chat/completions | POST | OpenAI Chat Completions 兼容问答 | 否 |

---

## POST /v1/chat/completions — OpenAI 兼容问答

**入口**：`api/routes/openai.py::chat_completions`
**鉴权**：不需要
**描述**：兼容 OpenAI Chat Completions 协议。取 `messages` 中最后一轮 user 内容作为问题，之前的 user/assistant 对作为历史；丢弃 role 非 `user`/`assistant` 或 content 非空字符串的消息。若有会话（`session_id` 或 Cookie 或“无显式历史时自动建会话”）则走多轮编排，否则用传入历史走单轮+改写。响应为**普通 JSON**，不实现流式 SSE（`stream` 仅被接收，不生效）。

### 请求参数

- Path 参数：无
- Query 参数：无
- Header 参数：无（Cookie `kb_session_{port}` 可选）
- 请求体（`ChatRequest`）

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| messages | Array\<ChatMessage\> | 是 | - | 对话消息列表；过滤后最后一条必须为 `user` |
| model | string \| null | 否 | null | 请求模型名；仅回显，缺省回显 `"ai-kb"` |
| session_id | string \| null | 否 | null | 会话 ID（多轮分支使用） |
| new_session | boolean | 否 | false | `true` 时忽略 Cookie 兜底、强制新建会话；未同时提供 `session_id` 且自带 `history` 时不建立会话，该字段为 no-op |
| stream | boolean | 否 | false | 是否流式；**当前实现不生效**，始终返回完整 JSON |
| stateless | boolean | 否 | false | `true` 时不建会话、不续 Cookie |

#### ChatMessage

| 字段名 | 类型 | 必填 | 说明 |
| :--- | :--- | :--- | :--- |
| role | string | 是 | `user` / `assistant`（其他值被丢弃） |
| content | string | 是 | 消息内容（非空字符串，否则被丢弃） |

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| id | string | 固定 `"chatcmpl-kb"` |
| object | string | 固定 `"chat.completion"` |
| model | string | 请求 `model` 或默认 `"ai-kb"` |
| choices | Array\<Choice\> | 回答选项（固定 1 条） |
| steps | Array\<Step\> | 步骤轨迹，见 [index.md 共享结构](./index.md#step步骤轨迹) |
| session_id | string \| null | 会话 ID（无会话时为 null） |
| resolved_query | string | 改写后的独立查询（无改写时为原问题） |
| ai_kb | object | 本服务扩展字段 |

#### Choice

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| index | integer | 固定 `0` |
| message | object | `{"role": "assistant", "content": "<answer>"}` |
| finish_reason | string | 固定 `"stop"` |

#### ai_kb

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| session_id | string \| null | 会话 ID |
| resolved_query | string | 独立查询 |
| latency_ms | integer | 本请求耗时（毫秒） |

### 错误

| 状态码 | 响应体 | 触发场景 |
| :--- | :--- | :--- |
| 400 | `{"detail": {"error": "invalid_messages", "detail": "messages 最后一条必须是 user"}}` | 过滤后为空，或最后一条不是 user |
| 422 | FastAPI 校验错误 | 请求体缺 `messages` 或类型不符 |
| 502 | `{"detail": {"error": "model_unavailable", ...}}` | LLM 生成失败 |
| 503 | `{"detail": {"error": "index_not_ready", ...}}` | 索引未就绪 |
