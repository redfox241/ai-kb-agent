# 知识库索引

> 本文件是 `docs/knowledge/` 的唯一入口。按“文件/目录 | 定位 | 加载时机”选择需要的叶子文件。
> `project-context.md` 为 propose/apply 必读；其余文件按任务范围按需加载。

| 文件/目录 | 定位 | 加载时机 |
| :--- | :--- | :--- |
| [project-context.md](project-context.md) | 项目总上下文：项目模式、业务域、架构风格、技术栈、运行与测试入口、待确认项 | propose/apply 必读 |
| [architecture.md](architecture.md) | 技术栈与架构全景：技术选型与版本、分层与模块、服务间通信、数据流、中间件、工程规范、风险项 | 涉及技术选型、分层结构、中间件、工程规范、部署与运行时配置时 |
| [domain-model.md](domain-model.md) | 业务能力地图：服务定位、核心业务场景、业务模块、领域对象模型、数据归属边界、事件流、状态机、业务规则（BR-01~BR-25）、角色边界、异常场景 | 涉及业务能力、领域对象、数据归属、状态机、业务规则与异常兜底时 |
| [service-boundary.md](service-boundary.md) | 极简服务边界：核心定位、核心职责、显性边界（不持有原文/不具备模型/不处理鉴权/不直接改代码） | 涉及服务边界判断、需求立项、架构评审时 |
| [service-meta.yaml](service-meta.yaml) | 结构化服务元数据：服务名/角色、上下游、owned_data、事件、capabilities、状态实体 | 涉及服务定位、上下游依赖、数据归属、事件与能力清单时 |
| [domain-mapping.md](domain-mapping.md) | 产品别名 → 业务域目录映射表（手动维护占位） | 涉及需求文档中的领域别名与知识库目录对齐时 |
| [database/index.md](database/index.md) | 数据模型清单：2 个 SQLite 库、7 张表的字段、默认值、枚举与索引 | 涉及表结构、字段、索引、枚举取值、数据归属时 |
| [database/er.md](database/er.md) | 表关系（ER）图与关联说明 | 涉及表间关系、数据模型设计、关联查询时 |
| [api/index.md](api/index.md) | API 接口清单：27 个 HTTP 业务路由、服务与端口、全局约定、错误码、共享数据结构与枚举 | 涉及接口清单、请求/响应契约、错误协议、枚举取值时 |
| [api/qa-api.md](api/qa-api.md) | 问答接口（`/ask`、`/ask_smart`、`/ask_eval`、`/ask_smart_disco`）出入参详情 | 涉及问答/多轮/评估/话语分析接口时 |
| [api/openai-api.md](api/openai-api.md) | OpenAI Chat Completions 兼容接口（`/v1/chat/completions`） | 涉及 OpenAI 兼容接入协议时 |
| [api/sessions-api.md](api/sessions-api.md) | 会话管理接口（列表/详情/重命名/重置/删除/导出/统计） | 涉及会话 CRUD 与导出时 |
| [api/analytics-api.md](api/analytics-api.md) | 评估与访问分析接口（`/api/eval/*`、`/api/visits`、`/api/visit/stats`、`/api/track`） | 涉及评估统计、访问记录、埋点接口时 |
| [api/admin-api.md](api/admin-api.md) | 运维接口（`/health`、`/index_report`、`/reindex_status`、`/reindex`、`/reindex_partial`） | 涉及健康检查、索引报告与重建时 |
| [api/pages-api.md](api/pages-api.md) | Web 页面与静态资源路由（`/`、`/chat`、`/single`、`/eval`、`/analysis`、`/static/*`） | 涉及前端页面路由与静态挂载时 |
| [api/internal-api.md](api/internal-api.md) | 内部调用接口：CLI / 应用服务 19 个命令入口（服务管理、kbtool、评测脚本） | 涉及命令行工具、服务管理、评测脚本入口时 |
| [prd/index.md](prd/index.md) | 需求资料归档入口（仅保留用户提供的需求资料，Archive 不复制 Proposal） | 涉及历史需求资料查阅时 |
| [exp/index.md](exp/index.md) | 经验库入口（需求执行中的可复用经验） | 涉及复用历史经验、踩坑与验证方式时 |
