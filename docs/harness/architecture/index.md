# 架构约束

> 规范性来源：`tests/test_architecture.py`（仓库已有机机械门禁，强制以下分层与结构规则）与
> `docs/knowledge/architecture.md`（扫描事实）。带「强制」标记的条目由测试固化；其余为当前设计与
> 现状事实，变更需经评审。

## 架构风格

- **强制**：单一进程单体应用（Modular Monolith），按四层单向依赖组织；唯一组合根为根目录
  `bootstrap.py`（`tests/test_architecture.py::test_bootstrap_is_the_only_composition_root`）。
- **强制**：分层以仓库根目录的顶层包体现，不得重建 `ai_kb/` 包
  （`test_layers_are_top_level_directories`）。
- 端口与适配器（Hexagonal）：`domain/ports.py` 定义 Protocol，`infra/` 提供实现，应用层通过注入依赖。
- 三份薄入口运行同一套代码，仅 Profile（端口/数据目录/overrides/功能开关）不同：`server.py`:8000（prod）、
  `server_auto.py`:8001（experiment）、`server_v3.py`:8002（test）。

## 模块/包结构

| 包 | 层级 | 职责 | 强制依赖约束 |
| :--- | :--- | :--- | :--- |
| `domain/` | 领域层 | 模型、端口（Protocol）、错误、纯工具 | **仅标准库**（`__future__`/`typing`/`dataclasses`/`enum`/`json`/`re`）；禁止 fastapi/starlette/httpx/sqlite3/numpy/yaml/pydantic/requests/uvicorn |
| `qa/` `retrieval/` `ingestion/` `conversations/` `analytics/` | 应用层 | RAG 流水线、多轮、检索、摄入、摘要、评估与访问 | 只依赖 `domain`；禁止 fastapi/starlette/httpx/sqlite3/pydantic/requests/uvicorn/api/bootstrap/web/infra/config/server/ui |
| `infra/` | 基础设施层 | 实现 domain 端口（HTTP/SQLite/文件/线程池/Trace 渲染） | 只实现端口；禁止 api/bootstrap/web/server/ui 与四个应用层包 |
| `api/` | 接入层 | FastAPI app / 路由 / 中间件 / DTO / presenter | 禁止直接 import `infra` 具体实现（组合根除外）；禁止 bootstrap/server/ui |
| `web/` | 静态资源 | HTML 模板 + 原生 JS/CSS + 页面注册 | 无后端依赖（禁止 api/bootstrap/server/ui/infra 与应用层） |
| `config/` | 启动配置 | Settings / Profile / OverridesStore | 见 `test_architecture.py` 分层约束 |
| `optimization/` | 自优化旁路 | 受限 ReAct、工具集、每日守护 | **强制隔离**：可用 `infra`/`analytics`，禁止 api/bootstrap/server/ui/web |
| `cli/` | 运维 | 服务管理（start/stop/status/health）+ kbtool | — |
| `bootstrap.py` | 组合根 | 唯一允许同时装配四层的入口 | **强制**：唯一组合根 |

- **强制**：根目录 `*.py` 仅允许 `server.py`、`server_auto.py`、`server_v3.py`、`bootstrap.py`、
  `version.py`（`test_root_python_modules_are_entrypoints_only`）。
- **强制**：`server.py` 为薄 shim（≤ 60 行、不含 `@app.`、只 import `bootstrap`）
  （`test_server_is_a_thin_shim`）；`server_auto.py`/`server_v3.py` 仅设置 `RAG_PORT`/`RAG_PROFILE`
  后委托 `server.py`，不重复装配应用。
- **强制**：各层禁止 `sys.path.insert`（`test_layers_have_no_sys_path_hacks`）。
- **强制**：Prompt 资产为带 `version:` frontmatter 的 Markdown，位于 `qa/prompts/`
  （`answer.md`/`rewrite.md`/`disco.md`/`summarize.md`；`test_prompt_assets_are_versioned_markdown`）。

## 服务间通信

- **内部**：进程内函数调用；`api` 路由通过组合根注入的运行时回调（`AskRuntime`/`AdminRuntime`/`DiscoRuntime`）
  调用应用层，避免接入层直接耦合 `infra`。
- **入站 HTTP**：FastAPI，端口 8000/8001/8002；27 个业务路由（见 `docs/knowledge/api/index.md`）。
- **出站 HTTP**（均需设置超时）：
  | 对端 | 端点 | 用途 |
  | :--- | :--- | :--- |
  | 主 LLM（默认 DeepSeek Anthropic 兼容） | `POST {LLM_BASE_URL}/v1/messages` | 生成/评分/改写回退/优化推理 |
  | OpenAI 兼容 LLM（可选） | `POST {LLM_BASE_URL}/v1/chat/completions` | `LLM_API_STYLE=openai` 时 |
  | Ollama Embedding | `POST http://localhost:11434/api/embeddings` | `nomic-embed-text` 向量化 |
  | Ollama Chat | `POST http://localhost:11434/api/chat` | `qwen3:4B-Instruct` 改写/话语分析/摘要 |
- **无** RPC / MQ；低分入队为本地文件队列，非消息中间件。

## 数据源约束

- **无外部数据库 / 无分库分表 / 无向量数据库**；SQLite（标准库 `sqlite3`，`PRAGMA journal_mode=WAL`）。
- 两个独立库：`sessions.db`（`schema_version`/`sessions`/`messages`/`session_entities`/`turn_traces`）与
  `analytics.db`（`eval_records`/`visit_records`），共 7 张表，均由本服务主写。
- 文件形态存储：索引快照（`var/index/`：`chunks.json`/`embeddings.npy`/`summary_index.json`/`meta.json`，
  原子写、最后提交 `meta.json`）、问答归档、优化队列/历史/运行期参数。详见 `database/index.md`。
- 知识原文只读：Markdown 知识库目录只扫描，不修改。

## 服务边界

本服务负责：知识库摄入与索引、混合检索、RAG 问答生成、多轮记忆、质量评估与访问分析、低分自优化闭环。
本服务不负责：不持有知识原文（外部所有者维护）、不训练/托管模型、不做鉴权与多租户、不直接改业务代码
（自优化仅四类受控动作）。详见 `docs/knowledge/service-boundary.md`。

## 技术栈版本

| 维度 | 选型 | 版本 |
| :--- | :--- | :--- |
| 语言 | Python | 3.14（README/CI；本机 venv 3.14.8） |
| Web 框架 / ASGI | FastAPI / uvicorn[standard] | 未固定 |
| DTO | Pydantic BaseModel | 未固定 |
| HTTP 客户端 | httpx | 未固定 |
| 数值计算 | NumPy | 未固定 |
| 配置解析 | PyYAML | 未固定 |
| 数据库 | SQLite（WAL） | 标准库 |
| 测试 | pytest | `>=8,<10` |
| CI | GitHub Actions | Python 3.14（`.github/workflows/test.yml`） |
| 容器化 / 缓存 / MQ / ES / APM | 无 | — |

> 依赖版本未在 `requirements*.txt` 固定，锁定策略待确认（见 `architecture.md` 第 6 节）。
