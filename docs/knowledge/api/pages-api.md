# 页面模块 API 文档

> 协议：HTTP（HTML / 静态资源）
> 基础路径：`/`
> 入口类：`api/routes/pages.py::register_pages` → `web/chat.py`、`web/single.py`、`web/eval.py`、`web/analysis.py`；静态挂载见 `api/app.py`
> 所有页面路由 `include_in_schema=False`，不出现在 OpenAPI 文档中。

---

## 接口列表

| 序号 | 路径 | 方法 | 功能 | 需要鉴权 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | / | GET | 聊天式前端页面（多轮） | 否 |
| 2 | /chat | GET | 聊天式前端页面（多轮） | 否 |
| 3 | /single | GET | 单轮问答页面 | 否 |
| 4 | /eval | GET | 多维评估页面 | 否 |
| 5 | /analysis | GET | 分析展示页面 | 否 |
| - | /static/* | GET | 前端静态资源（JS/CSS） | 否 |

---

## GET / — 聊天式前端

**入口**：`web/chat.py::register_chat_ui(app, port, "/")`
**鉴权**：不需要
**描述**：返回 `web/templates/chat.html` 渲染结果（多轮消息流 + 每轮轨迹 + 会话管理）。

### 请求参数

无。

### 响应

| 项 | 说明 |
| :--- | :--- |
| Content-Type | `text/html; charset=utf-8` |
| Body | HTML 文本；模板中的 `@PORT@` 占位符被替换为当前服务端口 |
| 静态依赖 | `/static/chat.js`、`/static/chat.css` |
| 会话身份 | 前端存 `sessionStorage`（按标签页隔离，刷新保留），不依赖服务端 Cookie 兜底；「新会话」通过请求体 `new_session=true` 让服务端强制新建 |

---

## GET /chat — 聊天式前端

**入口**：`web/chat.py::register_chat_ui(app, port, "/chat")`
**鉴权**：不需要
**描述**：与 `GET /` 相同页面（`chat.html`），提供独立路径便于灰度。

### 请求参数

无。

### 响应

同 `GET /`：`text/html`，`@PORT@` 已替换。静态依赖 `/static/chat.js`、`/static/chat.css`。

---

## GET /single — 单轮问答页面

**入口**：`web/single.py::register_ui(app, port, "/single")`
**鉴权**：不需要
**描述**：返回 `web/templates/single.html`（单轮模式界面）。

### 请求参数

无。

### 响应

| 项 | 说明 |
| :--- | :--- |
| Content-Type | `text/html; charset=utf-8` |
| Body | HTML 文本；`@PORT@` 已替换为端口 |
| 静态依赖 | `/static/single.js`、`/static/single.css` |

---

## GET /eval — 多维评估页面

**入口**：`web/eval.py::register_eval_ui(app, port)`
**鉴权**：不需要
**描述**：返回 `web/templates/eval.html`（输入问题 → 调 `/ask_eval` → 展示逐维度评分）。

### 请求参数

无。

### 响应

| 项 | 说明 |
| :--- | :--- |
| Content-Type | `text/html; charset=utf-8` |
| Body | HTML 文本；`@PORT@` 已替换为端口 |
| 静态依赖 | `/static/eval.js`、`/static/eval.css` |

---

## GET /analysis — 分析展示页面

**入口**：`web/analysis.py::register_analysis(app, port)`
**鉴权**：不需要
**描述**：返回 `web/templates/analysis.html`（聚合访问记录与评估记录，可视化各维度质量）。

### 请求参数

无。

### 响应

| 项 | 说明 |
| :--- | :--- |
| Content-Type | `text/html; charset=utf-8` |
| Body | HTML 文本；`@PORT@` 已替换为端口 |
| 静态依赖 | `/static/analysis.js`、`/static/analysis.css` |

---

## GET /static/* — 静态资源

**入口**：`api/app.py::create_app` 中 `app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")`
**鉴权**：不需要
**描述**：挂载 `web/static` 目录，按文件名返回静态资源。

### 请求参数

| 位置 | 参数名 | 类型 | 必填 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| Path | path | string | 是 | 资源相对路径，如 `chat.js`、`single.css` |

### 响应

按扩展名返回对应 Content-Type（`text/javascript`、`text/css` 等），文件不存在时 404。

### 可访问资源

`chat.js`、`chat.css`、`single.js`、`single.css`、`eval.js`、`eval.css`、`analysis.js`、`analysis.css`（见 `web/static/`）。
