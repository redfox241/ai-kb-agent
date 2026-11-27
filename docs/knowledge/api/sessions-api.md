# 会话管理模块 API 文档

> 协议：HTTP REST
> 基础路径：`/api`
> 入口类：`api/routes/sessions.py`（`router`）
> 数据源：`infra/sqlite_sessions.py::SqliteSessionRepository`（`app.state.session_repo` 工厂）

---

## 接口列表

| 序号 | 路径 | 方法 | 功能 | 需要鉴权 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | /api/sessions/stats | GET | 会话统计 | 否 |
| 2 | /api/sessions | GET | 会话列表 | 否 |
| 3 | /api/sessions/{session_id} | GET | 会话详情（会话/消息/实体/轨迹） | 否 |
| 4 | /api/sessions/{session_id} | DELETE | 删除会话 | 否 |
| 5 | /api/sessions/{session_id}/reset | POST | 重置会话上下文 | 否 |
| 6 | /api/sessions/{session_id} | PATCH | 重命名会话 | 否 |
| 7 | /api/sessions/{session_id}/export | GET | 导出会话为 Markdown | 否 |

> 路径参数 `session_id` 合法性：`^[A-Za-z0-9_-]{1,64}$`。除 `/stats` 与列表外，其余接口在会话不存在（含非法 ID）时返回 404 `{"detail": {"error": "session_not_found"}}`。
> 列表/统计默认按当前 `port` 作为 `channel` 过滤。

---

## GET /api/sessions/stats — 会话统计

**入口**：`api/routes/sessions.py::session_stats`
**鉴权**：不需要
**描述**：统计当前端口渠道的会话数、平均轮次、追问轮次与改写失败数。

### 请求参数

- Path 参数：无
- Query 参数：无（内部固定使用当前 app 端口作为 `channel`）

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| sessions | integer | 会话总数 |
| avg_turns | number | 平均轮次（保留 2 位小数） |
| total_turns | integer | 总轮次 |
| followup_turns | integer | `turn_id > 1` 的轨迹条数（追问轮次） |
| rewrite_failed | integer | `rewrite_failed=1` 的轨迹条数 |
| followup_rate | number | 追问率 = `followup_turns / total_turns`（3 位小数，无轮次为 0.0） |

---

## GET /api/sessions — 会话列表

**入口**：`api/routes/sessions.py::list_sessions`
**鉴权**：不需要
**描述**：按更新时间倒序列出会话，并附带统计。

### 请求参数

| 位置 | 参数名 | 类型 | 必填 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Query | limit | integer | 否 | 20 | 返回条数 |
| Query | offset | integer | 否 | 0 | 偏移 |
| Query | all_channels | boolean | 否 | false | `true` 时不过滤渠道（跨端口）；`false` 时按当前端口过滤 |

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| sessions | Array\<SessionSummary\> | 会话摘要列表，见 [index.md](./index.md#sessionsummary) |
| stats | object | 同 `GET /api/sessions/stats` 响应结构 |

---

## GET /api/sessions/{session_id} — 会话详情

**入口**：`api/routes/sessions.py::session_detail`
**鉴权**：不需要
**描述**：返回会话元信息、最近消息、实体与最近轨迹。

### 请求参数

| 位置 | 参数名 | 类型 | 必填 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Path | session_id | string | 是 | - | 会话 ID |
| Query | limit | integer | 否 | 40 | 返回消息条数 |

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| session | SessionState | 会话元信息，见 [index.md](./index.md#sessionstate) |
| messages | Array\<SessionMessage\> | 最近消息（按 turn_id、id 升序） |
| entities | Array\<string\> | 会话实体（最近活跃前 8 个） |
| traces | Array\<TurnTrace\> | 最近轨迹（最多 20 条，按 turn_id 倒序） |

#### SessionMessage

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| turn_id | integer | 所属轮次 |
| role | string | `user` / `assistant` |
| content | string | 消息内容 |
| resolved_query | string \| null | 该轮独立查询（仅 user 消息有值） |
| intent | string \| null | 意图（仅 user 消息有值） |
| citations | Array\<Citation\> | 引用列表（assistant 消息，来自 `citations_json` 解析；无则 `[]`） |
| created_at | string | 创建时间 |

##### Citation

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| id | string | 引用编号（如 `E1`） |
| title | string | 文档标题 |
| doc_path | string | 文档路径 |
| chunk_id | string | 知识块 ID |

#### TurnTrace

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| id | integer | 轨迹自增主键 |
| session_id | string | 会话 ID |
| turn_id | integer | 轮次 |
| channel | integer \| null | 渠道（端口） |
| raw_query | string \| null | 原始问题 |
| resolved_query | string \| null | 改写后查询 |
| intent | string \| null | 意图 |
| confidence | number \| null | 改写置信度 |
| needs_clarification | integer | 是否需要澄清（0/1） |
| rewrite_failed | integer | 改写是否失败（0/1） |
| entities | Array\<string\> | 实体（来自 `entities_json` 解析） |
| retrieved | Array\<RetrievedChunk\> | 检索命中（来自 `retrieved_json` 解析） |
| prompt_tokens | integer \| null | prompt token 估算 |
| completion_tokens | integer \| null | 补全 token 估算 |
| latency_ms | integer \| null | 本步耗时 |
| answer_hash | string \| null | 答案 MD5 前 12 位 |
| flags | object | 运行标记 `map<string,int>` |
| created_at | string | 记录时间 |

##### RetrievedChunk

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| chunk_id | string | 知识块 ID |
| doc_path | string | 文档路径 |
| score | number | 融合得分（4 位小数） |

### 错误

| 状态码 | 响应体 |
| :--- | :--- |
| 404 | `{"detail": {"error": "session_not_found"}}` |

---

## DELETE /api/sessions/{session_id} — 删除会话

**入口**：`api/routes/sessions.py::delete_session`
**鉴权**：不需要
**描述**：删除会话及其消息、实体、轨迹。

### 请求参数

| 位置 | 参数名 | 类型 | 必填 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| Path | session_id | string | 是 | 会话 ID |

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| deleted | string | 被删除的会话 ID |

### 错误

| 状态码 | 响应体 |
| :--- | :--- |
| 404 | `{"detail": {"error": "session_not_found"}}` |

---

## POST /api/sessions/{session_id}/reset — 重置会话

**入口**：`api/routes/sessions.py::reset_session`
**鉴权**：不需要
**描述**：清空消息、实体、轨迹，重置摘要与轮次计数（保留会话本身）。

### 请求参数

| 位置 | 参数名 | 类型 | 必填 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| Path | session_id | string | 是 | 会话 ID |

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| reset | string | 被重置的会话 ID |

### 错误

| 状态码 | 响应体 |
| :--- | :--- |
| 404 | `{"detail": {"error": "session_not_found"}}` |

---

## PATCH /api/sessions/{session_id} — 重命名会话

**入口**：`api/routes/sessions.py::rename_session`
**鉴权**：不需要
**描述**：修改会话标题（截断至 80 字符）并刷新更新时间。

### 请求参数

| 位置 | 参数名 | 类型 | 必填 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| Path | session_id | string | 是 | 会话 ID |

请求体（`SessionPatch`）

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| title | string | 否 | "" | 新标题（最大 80 字符） |

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| session | SessionState | 重命名后的会话，见 [index.md](./index.md#sessionstate) |

### 错误

| 状态码 | 响应体 |
| :--- | :--- |
| 404 | `{"detail": {"error": "session_not_found"}}` |

---

## GET /api/sessions/{session_id}/export — 导出会话

**入口**：`api/routes/sessions.py::export_session`
**鉴权**：不需要
**描述**：将会话导出为 Markdown 文本。

### 请求参数

| 位置 | 参数名 | 类型 | 必填 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| Path | session_id | string | 是 | 会话 ID |

### 响应

- Content-Type：`text/markdown; charset=utf-8`
- Body：纯文本 Markdown，结构如下（最多导出 400 条消息）：

```
# {标题或会话ID}

- 会话：`{session_id}`
- 轮次：{turn_count}
- 更新时间：{updated_at}

## 用户
{content}

## 助手
{content}
```

（不返回 JSON。）

### 错误

| 状态码 | 响应体 |
| :--- | :--- |
| 404 | `{"detail": {"error": "session_not_found"}}` |
