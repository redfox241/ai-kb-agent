# 运维模块 API 文档

> 协议：HTTP REST
> 基础路径：`/`（无统一前缀）
> 入口类：`api/routes/admin.py`（`router`）
> 运行时装配：`bootstrap.py::_build_ask_runtime` 之后的 `app.state.admin_runtime`（`AdminRuntime`）与 `_AdminState`

---

## 接口列表

| 序号 | 路径 | 方法 | 功能 | 需要鉴权 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | /health | GET | 健康检查 | 否 |
| 2 | /index_report | GET | 索引报告 | 否 |
| 3 | /reindex_status | GET | 重建进度 | 否 |
| 4 | /reindex | POST | 触发全量重建 | 否 |
| 5 | /reindex_partial | POST | 部分重建（当前等同全量） | 否 |

---

## GET /health — 健康检查

**入口**：`api/routes/admin.py::health`
**鉴权**：不需要
**描述**：返回服务存活与索引概要；`scripts/service.sh health` / `cli.service health` 依赖此接口探活。

### 请求参数

无。

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| status | string | 固定 `"ok"` |
| port | integer | 当前服务端口 |
| index | string | 索引状态，见 [IndexStatus](./index.md#indexstatus索引状态)：`empty` / `building` / `ready` / `failed` |
| n_chunks | integer | 知识块数量（索引不可读时为 0） |
| built_at | string \| null | 索引构建时间（`YYYY-MM-DDTHH:MM:SS`） |

---

## GET /index_report — 索引报告

**入口**：`api/routes/admin.py::index_report`
**鉴权**：不需要
**描述**：返回索引状态、错误、Vault 与索引目录路径。

### 请求参数

无。

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| status | string | 索引状态（同 `IndexStatus`） |
| n_chunks | integer | 知识块数量 |
| built_at | string \| null | 构建时间 |
| error | string \| null | 最近错误信息（构建失败或部分 embedding 失败） |
| vault | string | 知识库目录绝对路径（`RAG_VAULT_PATH` 解析结果） |
| index_dir | string | 索引目录绝对路径（`RAG_INDEX_PATH` 解析结果） |

---

## GET /reindex_status — 重建进度

**入口**：`api/routes/admin.py::reindex_status`
**鉴权**：不需要
**描述**：返回索引整体状态与重建进度。

### 请求参数

无。

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| status | string | 索引整体状态（`IndexStatus`） |
| reindex | ReindexProgress | 重建进度，见下 |
| error | string \| null | 最近错误 |
| kp | object | 预留的知识块级进度，固定 `{"status": "idle", "done": 0, "total": 0}` |

#### ReindexProgress

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| status | string | `idle` / `running` / `done` / `failed` |
| total | integer | 总知识块数 |
| done | integer | 已完成数 |
| current_file | string | 当前处理文件（可能为空串） |
| level | string | 处理层级（通常 `"chunk"`） |
| failed | integer | embedding 失败数 |
| failed_chunks | Array\<string\> | 失败知识块摘要（最多 20 条） |

---

## POST /reindex — 触发全量重建

**入口**：`api/routes/admin.py::reindex`
**鉴权**：不需要
**描述**：触发后台全量重建索引（`IndexService.rebuild(background=True)`）。若已在构建中则直接返回 `already_building`。

### 请求参数

无（无请求体）。

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| status | string | `"started"`（已触发重建）/ `"already_building"`（构建中，未重复触发） |

> 重建为异步后台线程，进度通过 `GET /reindex_status` 查询。

---

## POST /reindex_partial — 部分重建

**入口**：`api/routes/admin.py::reindex_partial`
**鉴权**：不需要
**描述**：语义上为部分重建；当前实现为本地简化，直接调用 `reindex`（等同全量重建）。

### 请求参数

无（无请求体）。

### 响应

同 `POST /reindex`：`{"status": "started"}` 或 `{"status": "already_building"}`。
