# 技术栈与架构全景

> 生成时间：2026-11-27
>
> 项目：AI-KB Agent —— 本地知识库 RAG 服务（Markdown vault → 混合检索 → 多轮问答 → 引用校验 → 评估与自优化）
>
> 版本：`0.2.0`（`version.py`）

## 1. 技术栈总览

| 维度 | 技术选型 | 版本 | 说明 |
| :--- | :--- | :--- | :--- |
| 语言 | Python | 3.14 | README / CI 指定 3.14；本机 venv 实测 3.14.8 |
| 依赖管理 | pip + venv | - | `requirements.txt` / `requirements-dev.txt`，无 `pyproject.toml`、无锁文件 |
| 任务入口 | Makefile | - | test / arch / run / gate / e2e 等 |
| Web 框架 | FastAPI | - | 依赖未固定版本 |
| ASGI 服务器 | uvicorn[standard] | - | `bootstrap.run_server()` 启动 |
| 请求/响应 DTO | Pydantic（BaseModel） | - | `api/schemas.py` |
| HTTP 客户端 | httpx | - | 调用 LLM / Ollama |
| 数值计算 | NumPy | - | 向量归一化、点积、`embeddings.npy` |
| 配置解析 | PyYAML | - | 读取 `auto_optimization/config.yaml` |
| 主 LLM | Anthropic 兼容（默认 DeepSeek） | - | `POST {base}/v1/messages`，可选 OpenAI 兼容 `/v1/chat/completions` |
| 本地 Embedding | Ollama | - | `nomic-embed-text`，`/api/embeddings` |
| 本地辅助模型 | Ollama | - | `qwen3:4B-Instruct`，`/api/chat`（查询改写 / Disco 分析） |
| 关系型存储 | SQLite（WAL） | - | 会话库 `sessions.db`、分析库 `analytics.db` |
| 向量索引 | 文件快照（JSON + .npy） | - | `var/index/`：chunks.json / embeddings.npy / summary_index.json / meta.json |
| 关键词检索 | 自研 BM25 | - | k1=1.5, b=0.75，中英文分词 + 中文 2/3-gram |
| 向量检索 | 余弦相似度 | - | 归一化点积 + 相似度阈值 |
| 前端 | HTML 模板 + 原生 JS/CSS | - | `web/templates` + `web/static`，无前端框架 |
| 测试框架 | pytest | `>=8,<10` | `requirements-dev.txt`、`pytest.ini` |
| 架构门禁 | pytest（AST import 检查） | - | `tests/test_architecture.py` |
| CI | GitHub Actions | - | `.github/workflows/test.yml`，Python 3.14 |
| 容器化 | 无 | - | 未发现 Dockerfile / docker-compose / k8s |
| 缓存 / MQ / 搜索引擎 | 无 | - | 未发现 Redis / Kafka / RocketMQ / RabbitMQ / Elasticsearch |
| APM / 监控 | 应用内 Trace + 访问日志 | - | 自研 `TraceEvent` + 请求 Request-Id；未发现 Prometheus / SkyWalking / Sentry |
| 代码规范工具 | 无 | - | 未发现 checkstyle / eslint / pylint / flake8 / mypy 配置 |

> 依赖版本说明：`requirements.txt` 与 `requirements-dev.txt` 均未固定具体版本（除 pytest 范围），故第三方库版本填 `-`，不做猜测。

## 2. 架构设计

### 2.1 整体架构

**形态：单一进程单体应用（Modular Monolith），按四层单向依赖组织，附带一个独立的“自优化 Agent 旁路”。**

同一代码库以三份薄入口运行在三个端口，仅 Profile（端口 / 数据目录 / overrides 路径 / 功能开关）不同：

| 端口 | 入口 | Profile | 用途 |
| :--- | :--- | :--- | :--- |
| 8000 | `server.py` | prod | 线上 |
| 8001 | `server_auto.py` | experiment | 自迭代试验 |
| 8002 | `server_v3.py` | test | 人工测试 |

`server.py` / `server_auto.py` / `server_v3.py` 均为薄 shim，最终统一由 `bootstrap.py`（唯一组合根）完成配置解析、依赖装配、运行时注入与 uvicorn 启动。

**分层与职责（四层单向依赖，见 `tests/test_architecture.py`）：**

```
domain/                        纯领域层：模型 / 端口(Protocol) / 错误 / 纯工具（仅标准库）
   ^
   ├── application 层：ingestion / retrieval / qa / conversations / analytics
   │        仅依赖 domain，禁止 fastapi / httpx / sqlite3 / api / infra / config
   │
   ├── infra/                   基础设施层：实现 domain 端口（HTTP / SQLite / 文件 / 线程池）
   │        只实现端口，禁止依赖 api / application / bootstrap / web
   │
   └── api/                     接入层：FastAPI app / 路由 / 中间件 / DTO / presenter
            禁止直接依赖 infra 具体实现（组合根除外）

web/        纯静态资源与页面注册（禁止依赖后端模块）
config/     启动配置：Settings / Profile / OverridesStore
optimization/   自优化旁路：可使用 infra/analytics，禁止依赖 api / server / web
cli/        服务管理（start/stop/status/health）与 kbtool
bootstrap.py    唯一允许同时 import 四层的组合根
```

**模块职责：**

| 目录 | 职责 |
| :--- | :--- |
| `domain/` | `models.py` 领域数据类与枚举；`ports.py` 端口协议（LLM / Embedder / SearchIndex / SessionRepository / AnalyticsRepository / Overrides / IndexStore / JobRunner 等） |
| `config/` | `settings.py` 环境变量 → frozen `Settings`；`profiles.py` prod/experiment/test；`overrides.py` 运行期白名单参数与 prompt_rule（缓存 / 原子写 / 备份 / 审计 / 回滚） |
| `ingestion/` | `vault.py` 扫描 Markdown；`frontmatter.py` 解析元数据；`chunking.py` 摘要块 + 正文分块；`index_service.py` 不可变索引快照 + 后台重建 + 原子持久化 |
| `retrieval/` | `bm25.py` 关键词召回；`vector.py` 向量召回；`fusion.py` 三路加权融合 + 会话软加权；`expansion.py` 父子捆绑；`service.py` 检索用例 |
| `qa/` | `pipeline.py` RAG 流水线；`multiturn.py` 多轮编排；`rewrite.py` 查询改写；`context.py` 上下文构建；`citation.py` 引用校验；`assistant.py` 模式门面；`disco.py` 话语分析；`prompts/`+`prompts.py` 版本化 Prompt；`trace.py` 追踪事件 |
| `conversations/` | `summarizer.py` 滚动摘要（按轮次异步触发） |
| `analytics/` | `repository.py`/`visit_repository.py` 仓储门面；`evaluation.py` 后台评估 + 低分入队；`archive.py` 归档；`service.py` 用例门面 |
| `optimization/` | 自优化旁路：`agent/trigger.py` 调度、`agent/optimizer_agent.py` 受限 ReAct、`agent/mcp_tools.py` 工具集、`agent/daily_benchmark_guard.py` 每晚守护；`utils/overrides.py`、`utils/scorer.py` |
| `api/` | `app.py` app 工厂；`middleware.py` Request-Id + 页面访问日志；`routes/*` 路由；`schemas.py` DTO；`runtime.py` 注入式运行时回调；`presenters.py`/`errors.py` |
| `web/` | `templates/*.html` + `static/*.js|css`（4 个页面：chat / single / eval / analysis），`pages.py` 暴露静态目录 |
| `infra/` | `llm.py` 主模型客户端；`embedding.py` Ollama 向量；`ollama_chat.py` 本地对话；`disco_client.py` Disco 分析；`sqlite_sessions.py`/`sqlite_analytics.py` 持久化；`index_files.py` 索引文件读写；`jobs.py` 线程池任务；`trace_presenter.py` 追踪渲染；`paths.py` 路径与环境加载 |
| `cli/` | `service.py` 进程管理（PID + socket + HTTP health）；`kbtool.py` 工具入口 |

**关键设计约束：**

- 单一组合根：`bootstrap.py` 是唯一同时装配四层的位置（架构门禁校验）。
- 端口与适配器（Hexagonal / Clean Architecture 风格）：`domain/ports.py` 定义 Protocol，`infra/` 提供实现，应用层通过注入依赖。
- 索引不可变快照：`IndexService` 先持久化再替换内存引用，持久化失败不破坏旧快照；重建在后台线程执行。
- 前端与后端解耦：Python 只注册路由与提供静态资源，页面逻辑在原生 JS。

### 2.2 代码分层

**判定：分层架构（“四层 + 端口适配器”），非严格 DDD/CQRS。**

- 分层规则由 `tests/test_architecture.py` 机械强制（AST import 检查），而非依赖约定：
  - `domain` 仅允许标准库（`typing` / `dataclasses` / `enum` / `json` / `re` 等）。
  - application 层（`qa` / `retrieval` / `ingestion` / `conversations` / `analytics`）只依赖 `domain`。
  - `infra` 只实现端口，不依赖 `api` / application / `bootstrap` / `web`。
  - `api` 不直接 import `infra` 具体实现（组合根除外）。
  - `web` 无后端依赖；`server*.py` 为薄 shim（≤60 行，只 import `bootstrap`）。
  - `optimization/` 作为隔离旁路，可用 `infra`/`analytics`，禁止依赖 `api`/`server`/`web`。
- 用例层通过门面暴露能力：`Assistant` 端口 / `AssistantService`（workflow、assisted、agent 三模式，agent 预留未实现）、`AnalyticsService`、`ChatService`、`RetrievalService`、`IndexService`。
- 没有 Controller/Service/Repository 的传统 MVC 三层命名，而是“接入层（api）→ 应用用例（application）→ 端口 → 基础设施（infra）”的六边形分层。

### 2.3 服务间通信

**内部：进程内函数调用。** 无 Feign / gRPC / Thrift / 消息队列；`api` 路由通过 `bootstrap.py` 注入的 `AskRuntime` / `AdminRuntime` / `DiscoRuntime` 回调调用应用层，避免接入层直接耦合 infra。

**外部（出站 HTTP）：**

| 对端 | 协议 / 端点 | 用途 |
| :--- | :--- | :--- |
| 主 LLM（默认 DeepSeek Anthropic 兼容） | `POST {LLM_BASE_URL}/v1/messages` | 答案生成、评估、改写回退、优化器推理 |
| OpenAI 兼容 LLM（可选） | `POST {LLM_BASE_URL}/v1/chat/completions` | `LLM_API_STYLE=openai` 时启用 |
| Ollama Embedding | `POST http://localhost:11434/api/embeddings` | `nomic-embed-text` 向量化 |
| Ollama Chat | `POST http://localhost:11434/api/chat` | `qwen3:4B-Instruct` 查询改写 / Disco 分析 |
| 本服务（优化器内部） | HTTP → 8000/8001/8002 | 优化器、评测脚本通过 HTTP 调用问答接口 |

**对外接口（入站 HTTP，均挂载在 FastAPI app）：**

| 接口 | 说明 |
| :--- | :--- |
| `POST /ask` | 单轮问答（rewrite=False） |
| `POST /ask_smart` | 多轮问答（rewrite=True） |
| `POST /ask_eval` | 问答 + 评估 |
| `POST /ask_smart_disco` | 检索 + 话语分析 + 生成 |
| `POST /v1/chat/completions` | OpenAI 兼容对话口 |
| `GET/POST/PATCH/DELETE /api/sessions/*` | 会话管理 |
| `GET /api/eval/*`、`GET /api/visits`、`POST /api/track` | 评估 / 访问 / 埋点 |
| `GET /health`、`GET /index_report`、`GET /reindex_status`、`POST /reindex` | 运维 |
| 页面 `/`、`/chat`、`/single`、`/eval`、`/analysis` | Web UI |

### 2.4 核心数据流

```
Markdown vault
  └─(ingestion) 扫描 → frontmatter → 摘要块 + 正文分块 → 批量 embedding → 索引快照落盘(var/index)
                                                                            │
用户问题 ──(API)──▶ (qa.multiturn) 改写/门控 ──▶ (retrieval) BM25 + 语义 + 改写语义
                              └─▶ 三路加权融合(1:2:1, wiki/knowledge×1.15) → 会话软加权
                              └─▶ 父子捆绑(摘要 + 正文 Top2) → 上下文构建(token 预算)
                              └─▶ 主 LLM 生成 → 引用校验([E1]..[En]) → Trace
                              └─▶ SQLite 会话落库 → 异步滚动摘要
                              └─▶ 异步评估落库(SQLite) → 低分(<阈值)入队
                                                          └─▶ optimization 旁路 Agent
                                                              → overrides(prompt_rule/param) → 热读取生效
```

## 3. 中间件与运行时配置

| 类型 | 选型 | 用途 | 证据 |
| :--- | :--- | :--- | :--- |
| 数据库（会话） | SQLite WAL | 会话 / 消息 / 实体 / 轨迹持久化 | `infra/sqlite_sessions.py` `_SCHEMA`（`PRAGMA journal_mode=WAL`） |
| 数据库（分析） | SQLite | 评估记录 + 访问记录 | `infra/sqlite_analytics.py` `_SCHEMA` |
| 索引存储 | 文件（JSON + .npy） | chunks / embeddings / summary 索引 / meta 原子写 | `infra/index_files.py` `write_snapshot` |
| 后台任务 | 进程内线程池 | 索引重建、滚动摘要、后台评估 | `infra/jobs.py` `ThreadJobRunner` |
| 运行期参数 | OverridesStore（JSON 文件） | 白名单参数 + prompt_rule，热读取 / 备份 / 审计 / 回滚 | `config/overrides.py` |
| Request-Id | 中间件 | 请求追踪 + 页面访问落库 | `api/middleware.py` |
| Trace | 自研事件 | 检索 / 生成各阶段耗时与输入输出 | `qa/trace.py`、`infra/trace_presenter.py` |
| 缓存 | 无 | <!-- TODO: 待确认：未发现 Redis/Memcached 或进程内 LRU 缓存配置 --> | - |
| 消息队列 | 无 | <!-- TODO: 待确认：低分入队为本地 JSON 队列，非 MQ --> | `auto_optimization/logs/pending_queue.json` |
| 搜索引擎 | 无 | 检索为自研 BM25 + NumPy 余弦 | `retrieval/bm25.py`、`retrieval/vector.py` |

**环境变量与端口（`config/settings.py` / `.env.example`）：**

| 配置键 | 默认 | 说明 |
| :--- | :--- | :--- |
| `RAG_PORT` | 由 Profile 决定（8000/8001/8002） | 服务端口 |
| `RAG_PROFILE` | 按端口推断 | prod / experiment / test |
| `RAG_AUTO_PORT` / `RAG_V3_PORT` | 8001 / 8002 | 兼容入口端口 |
| `LLM_API_STYLE` | `anthropic` | `anthropic` 或 `openai` |
| `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` | `https://api.deepseek.com/anthropic` / 环境注入 / `deepseek-v4-flash` | 主模型 |
| `LLM_MAX_TOKENS` / `LLM_TIMEOUT` | 8000 / 180 | 生成参数 |
| `OLLAMA_EMBED_URL` / `OLLAMA_EMBED_MODEL` | `http://localhost:11434/api/embeddings` / `nomic-embed-text` | 向量 |
| `OLLAMA_CHAT_URL` / `OLLAMA_CHAT_MODEL` | `http://localhost:11434/api/chat` / `qwen3:4B-Instruct` | 本地辅助 |
| `LLM_REWRITE_PROVIDER` | `ollama` | 改写模型来源（main 回退主模型） |
| `RAG_VAULT_PATH` / `RAG_INDEX_PATH` | `vault/` / `var/index` | 知识库与索引 |
| `RAG_SESSION_DB` / `RAG_EVAL_DB` | `var/db/sessions.db` / `var/db/analytics.db` | SQLite 路径 |
| `RAG_OVERRIDES` / `AIKB_DATA_DIR` / `AIKB_PROMPT_DIR` | Profile / `var` / `qa/prompts` | 覆盖与数据目录 |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` / `EMBED_BATCH_SIZE` / `EMBED_CONCURRENCY` | 800 / 100 / 16 / 8 | 摄入 |
| `TOP_K` / `MAX_CONTEXT_CHUNKS` / `SIMILARITY_THRESHOLD` / `MAX_SOURCES` | 30 / 30 / 0.3 / 10 | 检索 |
| `BM25_K1` / `BM25_B` | 1.5 / 0.75 | BM25 |
| `MULTITURN_ENABLED` / `REWRITE_MODE` / `MAX_HISTORY_TURNS` | True / auto / 3 | 多轮 |
| `SUMMARY_EVERY_TURNS` / `SUMMARY_MAX_TOKENS` / `REPEAT_PENALTY` | 6 / 1200 / 0.85 | 摘要与重复惩罚 |
| `JOB_MAX_WORKERS` | 4 | 线程池 |

> 注意：`.env` 默认从 Claude `settings.json` 的 `env` 注入密钥与环境变量，且为 localhost 追加 `NO_PROXY`（`infra/paths.py` `load_env`）。生产密钥不落盘 `.env`。

## 4. 自优化子系统（Agent 旁路）

独立于主请求链路，作为受控旁路存在：

- **触发**：评估总分 ≤ `trigger.immediate_threshold`（默认 6）即时入队；守护进程轮询；每日巡检。
- **优化器**：`optimization/agent/optimizer_agent.py` 采用受限 ReAct，只允许四类动作：`prompt_rule` / `param_change` / `knowledge_gap` / `give_up`，输出结构化 JSON。
- **变更落地**：写入 `auto_optimization/overrides.json`，由 `config.OverridesStore` 白名单校验 + 备份 + 审计 + 回滚，`bootstrap.get_param()` / `effective_prompt()` 热读取；不直接改代码。
- **验收守护**：`optimization/agent/daily_benchmark_guard.py` 每晚跑全量 benchmark 对比基线，明显回退时回滚。
- **工具集**：`optimization/agent/mcp_tools.py` 提供单题验证、打分、测试服务、查归档、跑 benchmark、查历史等能力（kbtool 复用）。
- **数据目录**：`auto_optimization/`（benchmark / overrides / logs）。

## 5. 工程规范

| 规范项 | 工具 | 配置文件 | 说明 |
| :--- | :--- | :--- | :--- |
| CI/CD | GitHub Actions | `.github/workflows/test.yml` | push / pull_request 触发；Python 3.14；安装 requirements-dev 后跑 pytest |
| 架构门禁 | pytest + AST | `tests/test_architecture.py` | 强制四层 import 规则、薄 shim、组合根唯一、Prompt 资产版本化 |
| 测试框架 | pytest | `pytest.ini` | `testpaths = tests`，`addopts = -ra` |
| 测试目录 | pytest | `tests/` | 35 个测试文件 + 快照 `tests/snapshots/single_turn.json` |
| 覆盖率 | 无配置 | - | 未发现 JaCoCo / coverage / pytest-cov 配置 |
| 代码规范 | 无 | - | 未发现 lint / format 工具配置 |
| 容器化 | 无 | - | 未发现 Dockerfile / docker-compose / k8s |
| 发布门禁 | Shell | `scripts/release_gate.sh` | pytest + 架构门禁 + 启动 `/health` 探活 |
| E2E 冒烟 | Chrome headless | `scripts/e2e_browser.sh` | 启动测试端口，校验页面结构与健康 |
| 服务管理 | Python CLI | `cli/service.py` / `scripts/service.sh` | start/stop/restart/status/health（PID + socket 探活 + HTTP health） |
| 评测脚本 | Python | `scripts/eval_agent.py` / `scripts/eval_multiturn.py` / `scripts/benchmark_backfill.py` | Agent 配对评测、多轮评测、基线回填 |
| 配置分层 | 代码 | `config/settings.py` / `profiles.py` / `overrides.py` | Settings（启动不变）/ Profile（部署差异）/ Overrides（运行期受控变更） |
| Prompt 资产化 | Markdown + 严格渲染 | `qa/prompts/*.md`、`qa/prompts.py` | frontmatter 带 `version`；变量缺失/未知直接报错；版本号进 trace |

## 6. 风险与待确认项

- `requirements*.txt` 未固定依赖版本，存在环境漂移风险（无锁文件）。<!-- TODO: 待确认：是否有内部制品源或部署侧版本约束 -->
- 未发现容器化与自动化部署描述，部署方式为本地 venv + 进程管理。<!-- TODO: 待确认：生产部署与进程守护方式 -->
- 未发现外部 APM / 指标导出，可观测性依赖应用内 Trace 与 SQLite 访问记录。<!-- TODO: 待确认：是否需要接入 Prometheus / OpenTelemetry -->
- Agent 模式的 `AnswerMode.AGENT` 仅预留入口，调用会抛 `ModelUnavailable`（`qa/assistant.py`）。
