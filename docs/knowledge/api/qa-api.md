# 问答模块 API 文档

> 协议：HTTP REST
> 基础路径：`/`（无统一前缀）
> 入口类：`api/routes/ask.py`（`router`）、`api/routes/disco.py`（`router`）
> 运行时装配：`bootstrap.py::_build_ask_runtime` / `_build_disco_service`

---

## 接口列表

| 序号 | 路径 | 方法 | 功能 | 需要鉴权 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | /ask | POST | 单轮问答（默认走多轮会话） | 否 |
| 2 | /ask_smart | POST | 多轮问答（启用查询改写） | 否 |
| 3 | /ask_eval | POST | 多轮问答 + 即时多维评估 | 否 |
| 4 | /ask_smart_disco | POST | 检索 + 话语分析 + 生成 | 否 |

> 说明：`/ask`、`/ask_smart`、`/ask_eval` 共用请求体 `AskRequest`。当 `MULTITURN_ENABLED=true`（默认）且请求体 `stateless != true` 时走**多轮会话分支**（返回“多轮响应结构”）；否则走**单轮分支**（返回“单轮响应结构”）。`/ask_smart_disco` 无会话、仅有单轮响应结构。

---

## 请求体（AskRequest，三接口共用）

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| question | string | 是 | - | 用户问题 |
| top_k | integer \| null | 否 | null | 预留字段；**当前实现未使用** |
| session_id | string \| null | 否 | null | 会话 ID（`^[A-Za-z0-9_-]{1,64}$`）；缺省/非法时回退 Cookie 或新建会话 |
| new_session | boolean | 否 | false | `true` 时忽略 Cookie 兜底、强制新建会话（优先级高于 `session_id`）；新建后响应以新 sid 覆盖 Cookie |
| reset | boolean | 否 | false | 是否在本次问答前重置会话上下文（仅多轮分支生效） |
| stateless | boolean | 否 | false | `true` 时强制不走会话，走单轮分支 |

---

## POST /ask — 单轮问答

**入口**：`api/routes/ask.py::ask` → `_run(endpoint="ask", rewrite=False, evaluate=False, include_port=False)`
**鉴权**：不需要
**描述**：单轮问答入口。默认（`stateless=false`）会解析/创建会话并走多轮编排；`stateless=true` 时为纯单轮。

### 请求参数

- Path 参数：无
- Query 参数：无
- Header 参数：无（Cookie `kb_session_{port}` 可选，用于续接会话）
- 请求体：`AskRequest`（见上）

### 响应

**A. 多轮分支（`stateless != true` 且多轮开启）**

返回“多轮响应结构”，字段见 [多轮响应结构](#多轮响应结构legacy-chat-result)。`/ask` 的 `rewrite=False`（不做查询改写）；不含 `evaluation`。由于 `_chat_v2` 会补 `port`，该分支响应也含 `port`。

**B. 单轮分支（`stateless=true` 或多轮关闭）**

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| question | string | 原问题 |
| answer | string | 答案文本 |
| sources | Array\<Source\> | 参考来源，见 [index.md 共享结构](./index.md#source来源) |
| steps | Array\<Step\> | 步骤轨迹，见 [index.md 共享结构](./index.md#step步骤轨迹) |

> 单轮分支不含 `port`、`session_id`、`turn_id`、`memory`、`citations`、`followups`、`flags`、`latency_ms`。

---

## POST /ask_smart — 多轮问答

**入口**：`api/routes/ask.py::ask_smart` → `_run(endpoint="ask_smart", rewrite=True, evaluate=False, include_port=True)`
**鉴权**：不需要
**描述**：启用查询改写的问答；有会话时走多轮编排，无会话（`stateless=true`）时走单轮 + 改写。多轮分支下每次响应都会 `Set-Cookie` 绑定会话（显式 `session_id` 时仍绑定）。

### 请求参数

同 `AskRequest`（见上）。`reset` 在多轮分支可清空历史；`stateless=true` 时忽略 `reset` / `session_id` / `new_session`（不建会话）。

### 响应

**A. 多轮分支**：返回“多轮响应结构”（见下），含 `port`。

**B. 单轮分支**：

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| question | string | 原问题 |
| answer | string | 答案文本 |
| sources | Array\<Source\> | 参考来源 |
| steps | Array\<Step\> | 步骤轨迹 |
| port | integer | 当前服务端口 |

### 多轮响应结构（Legacy Chat Result）

> 由 `api/presenters.py::chat_result_to_legacy` 产出，`_chat_v2` 再补 `port`。`/ask_smart` 与 `/ask_eval` 的多轮分支均使用此结构。

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| question | string | 原问题 |
| answer | string | 答案文本 |
| sources | Array\<Source\> | 参考来源（按文件去重，最多 `MAX_SOURCES`，默认 10） |
| steps | Array\<Step\> | 步骤轨迹（`resolve` + 检索 + `expand`/`context`/`generate`/`cite` 等） |
| session_id | string \| null | 会话 ID（单轮/无会话时为 null；但进入多轮分支时非空） |
| turn_id | integer \| null | 本轮次编号（第 1 轮为 1）；无会话时为 null |
| resolved_query | string | 改写后的独立查询 |
| intent | string | 意图枚举，见 [Intent](./index.md#intent意图) |
| confidence | number | 改写置信度（0-1） |
| memory | MemoryStats | 见 [index.md](./index.md#memorystats) |
| citations | CitationCheck | 见 [index.md](./index.md#citationcheck) |
| followups | Array\<string\> | 建议追问 |
| flags | object | 运行标记，`map<string,int>`；键包括 `rewrite_failed`、`topic_isolated`、`fallback_raw`、`fallback_concat`、`clarified`、`no_evidence`、`citation_invalid`、`citation_missing`，缺省不出现 |
| latency_ms | integer | 本请求耗时（毫秒） |
| port | integer | 当前服务端口 |
| evaluation | EvalResult \| null | 仅 `/ask_eval` 存在，见 [EvalResult](./index.md#evalresult评估结果) |

---

## POST /ask_eval — 多轮问答 + 即时评估

**入口**：`api/routes/ask.py::ask_eval` → `_run(endpoint="ask_eval", rewrite=True, evaluate=True, include_port=True)`
**鉴权**：不需要
**描述**：在问答基础上同步调用多维评分器（`evaluate_and_record`），并把 `evaluation` 放入响应；同时落库评估记录、低分时可能入队自优化。

### 请求参数

同 `AskRequest`（见上）。

### 响应

**A. 多轮分支**：返回“多轮响应结构”，额外含 `evaluation`（`EvalResult | null`，评分重试失败时为 null）。

**B. 单轮分支**：

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| question | string | 原问题 |
| answer | string | 答案文本 |
| sources | Array\<Source\> | 参考来源 |
| steps | Array\<Step\> | 步骤轨迹 |
| evaluation | EvalResult \| null | 多维评估结果，见 [EvalResult](./index.md#evalresult评估结果) |
| port | integer | 当前服务端口 |

---

## POST /ask_smart_disco — 检索 + 话语分析 + 生成

**入口**：`api/routes/disco.py::ask_smart_disco`
**鉴权**：不需要
**描述**：检索 → 父子捆绑扩展 → 话语分析（论证树 / 关系网 / 提纲，调用本地 Ollama）→ 生成答案。无会话、不落库会话（仅记录访问与异步评估）。

### 请求参数

请求体同为 `AskRequest`，但**仅使用 `question`**；`session_id`、`new_session`、`reset`、`stateless`、`top_k` 均被忽略。

| 字段名 | 类型 | 必填 | 说明 |
| :--- | :--- | :--- | :--- |
| question | string | 是 | 用户问题 |

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| question | string | 原问题 |
| answer | string | 生成答案；无检索结果时为固定兜底文案“当前知识库中未找到相关内容。” |
| sources | Array\<Source\> | 参考来源 |
| disco | object | 话语分析结果，结构 `{trees: string, graph: string, outline: string}`；失败降级为空串 |
| steps | Array\<Step\> | 步骤轨迹（含 `expand` / `disco` / `context` / `generate` / `cite`） |
| port | integer | 当前服务端口 |

#### disco 字段

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| trees | string | 论证树（结论/前提/辅助） |
| graph | string | 关系网（支持/矛盾/因果/补充） |
| outline | string | 写作提纲 |

> 错误：`/ask_smart_disco` 生成阶段失败时抛 `model_unavailable`（502）；索引未就绪时抛 `index_not_ready`（503）。注意：Disco 生成异常在 `qa/disco.py` 中未包装为 `ModelUnavailable`，会冒泡为未处理异常（HTTP 500）；检索阶段经流水线抛 `IndexNotReady`。
