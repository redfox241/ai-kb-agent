# 评估与访问分析模块 API 文档

> 协议：HTTP REST
> 基础路径：`/api`
> 入口类：`api/routes/analytics.py`（`router`）
> 数据源：`analytics/service.py::AnalyticsService` → `infra/sqlite_analytics.py::SqliteAnalyticsRepository`（`app.state.analytics`）

---

## 接口列表

| 序号 | 路径 | 方法 | 功能 | 需要鉴权 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | /api/eval/stats | GET | 评估统计 | 否 |
| 2 | /api/eval/history | GET | 评估历史 | 否 |
| 3 | /api/track | POST | 页面访问埋点 | 否 |
| 4 | /api/visits | GET | 访问记录列表 | 否 |
| 5 | /api/visit/stats | GET | 访问统计 | 否 |

---

## GET /api/eval/stats — 评估统计

**入口**：`api/routes/analytics.py::eval_stats`
**鉴权**：不需要
**描述**：`eval_records` 表的汇总统计：总数、各维度均值、分档计数、按天趋势。

### 请求参数

无。

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| total | integer | 评估记录总数 |
| avg | object | 均值，见下 |
| grades | object | 分档计数，见下 |
| trend | Array\<EvalTrend\> | 按天趋势 |

#### avg

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| total | number \| null | 总分均值 |
| accuracy | number \| null | 准确性均值 |
| relevance | number \| null | 相关性均值 |
| completeness | number \| null | 完整性均值 |
| clarity | number \| null | 清晰度均值 |
| source_support | number \| null | 来源支撑均值 |

> 均值四舍五入 2 位小数；无记录时为 null。

#### grades

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| good | integer | 总分 ≥ 8 的记录数 |
| mid | integer | 6 ≤ 总分 < 8 的记录数 |
| bad | integer | 总分 < 6 的记录数 |

#### EvalTrend

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| day | string | 日期 `YYYY-MM-DD` |
| count | integer | 当日记录数 |
| avg_total | number \| null | 当日总分均值 |

---

## GET /api/eval/history — 评估历史

**入口**：`api/routes/analytics.py::eval_history`
**鉴权**：不需要
**描述**：按 id 倒序查询评估记录，支持总分区间与关键字过滤。

### 请求参数

| 位置 | 参数名 | 类型 | 必填 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Query | limit | integer | 否 | 50 | 返回条数 |
| Query | offset | integer | 否 | 0 | 偏移 |
| Query | min_total | number | 否 | null | 总分下限（含） |
| Query | max_total | number | 否 | null | 总分上限（含） |
| Query | q | string | 否 | null | 关键字（匹配 question 或 answer 的 LIKE） |

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| rows | Array\<EvalRecord\> | 评估记录列表 |
| limit | integer | 回显 limit |
| offset | integer | 回显 offset |

#### EvalRecord

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| id | integer | 记录自增 ID |
| ts | string | 记录时间 |
| question | string | 问题 |
| answer | string | 答案（截断 4000 字） |
| total | number \| null | 总分 |
| accuracy | number \| null | 准确性 |
| relevance | number \| null | 相关性 |
| completeness | number \| null | 完整性 |
| clarity | number \| null | 清晰度 |
| source_support | number \| null | 来源支撑 |
| reason | string \| null | 评分理由 |
| strengths | Array\<string\> | 优点（JSON 解析） |
| weaknesses | Array\<string\> | 不足（JSON 解析） |
| suggestion | string \| null | 建议 |
| port | integer \| null | 服务端口 |
| latency_ms | integer \| null | 耗时 |

---

## POST /api/track — 页面访问埋点

**入口**：`api/routes/analytics.py::track`
**鉴权**：不需要
**描述**：前端页面自行上报一次页面访问（`kind="page"`）。内部异常被吞掉，始终返回成功。

### 请求参数

请求体（`TrackRequest`）

| 字段名 | 类型 | 必填 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| path | string | 否 | "/" | 页面路径 |
| title | string \| null | 否 | null | 页面标题；落库时作为 `endpoint`，缺省为 `"page"` |

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| ok | boolean | 固定 `true` |

> 注：接入中间件还会对非 `/api/`、非 `/static/` 的页面请求自动记录页面访问（`kind="page"`）。

---

## GET /api/visits — 访问记录列表

**入口**：`api/routes/analytics.py::visits`
**鉴权**：不需要
**描述**：按 id 倒序查询访问记录，支持 kind 与关键字过滤。

### 请求参数

| 位置 | 参数名 | 类型 | 必填 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Query | limit | integer | 否 | 50 | 返回条数 |
| Query | offset | integer | 否 | 0 | 偏移 |
| Query | kind | string | 否 | null | `query` 或 `page`；其他值不过滤 |
| Query | q | string | 否 | null | 关键字（匹配 question / path / endpoint） |

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| rows | Array\<VisitRecord\> | 访问记录列表 |
| limit | integer | 回显 limit |
| offset | integer | 回显 offset |

#### VisitRecord

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| id | integer | 记录自增 ID |
| ts | string | 记录时间 |
| kind | string | `query`（问答访问）/ `page`（页面访问） |
| path | string \| null | 页面路径 |
| question | string \| null | 问题（截断 500 字） |
| endpoint | string \| null | 端点标识（问答为 `/ask` 等；页面为 `METHOD path` 或标题） |
| n_sources | integer \| null | 来源数 |
| n_steps | integer \| null | 步骤数 |
| latency_ms | integer \| null | 耗时 |
| status | string \| null | `ok` / `error` |
| port | integer \| null | 服务端口 |

---

## GET /api/visit/stats — 访问统计

**入口**：`api/routes/analytics.py::visit_stats`
**鉴权**：不需要
**描述**：访问记录汇总：总数、按 kind 分组、今日数、查询延迟、错误数、按天趋势。

### 请求参数

无。

### 响应

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| total | integer | 访问记录总数 |
| by_kind | object | `{"query": int, "page": int}` |
| today | integer | 今日访问数 |
| avg_latency_ms | integer \| null | `kind=query` 的平均延迟（毫秒，四舍五入） |
| max_latency_ms | integer \| null | `kind=query` 的最大延迟 |
| errors | integer | `status != 'ok'` 的记录数 |
| trend | Array\<VisitTrend\> | 最近 30 天趋势（按天升序） |

#### VisitTrend

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| day | string | 日期 `YYYY-MM-DD` |
| count | integer | 当日访问总数 |
| query | integer | 当日问答访问数 |
