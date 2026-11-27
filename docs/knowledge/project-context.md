# 项目上下文

- **project-mode**: brownfield
- **业务域**: 本地 Markdown 知识库 RAG 问答与质量自优化（领域层·自包含核心域）
- **架构风格**: 单一进程单体应用（Modular Monolith），四层单向依赖 + 端口适配器（Hexagonal），附带独立自优化 Agent 旁路
- **技术栈**: Python 3.14 / FastAPI + uvicorn / SQLite（WAL）
- **判定依据**:
  - brownfield: 当前仓库已有业务代码与既有系统约束，技术方案按兼容演进设计评审
- **评审重点**: 现有系统兼容性、影响范围、迁移成本（历史回归基线以 `tests/` 与 `tests/test_architecture.py` 为准）

## 关键事实

- **服务定位**: 把本地 Markdown 知识库变成可检索、可追问、带引用、可评估、可自我优化的问答服务；本地单租户，无鉴权。
- **三部署位**: 生产 `server.py`:8000 / 自迭代试验 `server_auto.py`:8001 / 人工测试 `server_v3.py`:8002，共用 `bootstrap.py` 组合根，仅 Profile 不同。
- **存储**: 无外部数据库、无 Redis/MQ/搜索引擎；2 个 SQLite 库（`sessions.db`、`analytics.db`，共 7 张表）+ 文件形态索引快照（`var/index/`）。
- **外部依赖**: 主 LLM（Anthropic/OpenAI 兼容）、Ollama 向量化、Ollama 本地小模型、本地 Markdown 知识库目录（只读）。

## 运行与测试入口

- 运行：`make run`（`scripts/service.sh start`）；端口 8000/8001/8002，健康检查 `GET /health`
- 单元测试：`make test`（`pytest -q`，`testpaths = tests`）
- 架构门禁：`make arch`（`tests/test_architecture.py`，AST import 检查四层规则）
- 发布门禁：`make gate`（`scripts/release_gate.sh`：pytest + 架构门禁 + `/health` 探活）
- E2E 冒烟：`make e2e`（`scripts/e2e_browser.sh`）

## 待确认项

- 生产部署与进程守护方式、依赖版本锁定（`requirements*.txt` 未固定版本）、可观测性接入方案，详见 `architecture.md` 第 6 节。
- 团队业务域蓝图中的正式域名与角色划分（`service-meta.yaml` 中 `domain` 仍为 `null`）。
