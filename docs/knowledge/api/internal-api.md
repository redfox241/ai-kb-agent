# 内部调用接口文档

> 协议：CLI / Python 服务接口
> 说明：本项目无 Thrift / gRPC / Dubbo 服务定义。内部调用接口由「运维 CLI」与「应用服务/端口」两部分组成。

---

## 接口列表

### CLI 命令入口（19 个）

| 序号 | 命令 | 子命令/开关 | 功能 |
| :--- | :--- | :--- | :--- |
| 1 | `python -m cli.service start` | `--skip-daemon` `--no-wait` `--wait N` | 启动 8000/8001/8002 与自演进守护进程 |
| 2 | `python -m cli.service stop` | 同通用参数 | 停止守护进程与三个服务 |
| 3 | `python -m cli.service restart` | 同通用参数 | 先 stop 再 start |
| 4 | `python -m cli.service status` | - | 打印 PID / 端口 / 状态 |
| 5 | `python -m cli.service health` | - | 调 `/health` 探活（全可达返回 0） |
| 6 | `python -m cli.kbtool verify <question>` | `--port` `--times` | 单题验证（取 `--times` 次评分均值） |
| 7 | `python -m cli.kbtool test <question>` | `--port` | 向 RAG 服务发问 |
| 8 | `python -m cli.kbtool score` | `--question` `--answer` | 对问答对评分 |
| 9 | `python -m cli.kbtool history` | `--n` | 查看优化历史 |
| 10 | `python -m cli.kbtool scores` | `--min` `--max` `--limit` | 查历史评分记录 |
| 11 | `python -m cli.kbtool benchmark` | `--port` `--sample` | 全量 / 抽样 benchmark |
| 12 | `python -m optimization.agent.trigger --incident <file>` | - | 处理一个低分事件 |
| 13 | `python -m optimization.agent.trigger --process-queue` | - | 处理积压队列 |
| 14 | `python -m optimization.agent.trigger --daily-patrol` | - | 每日巡检 |
| 15 | `python -m optimization.agent.trigger --daemon` | - | 常驻守护进程（周期消费队列 + 定时巡检） |
| 16 | `python -m optimization.agent.trigger --list-failures` | - | 列出待人工处理的失败 |
| 17 | `python -m optimization.agent.trigger --mark-resolved <hash>` | - | 标记某问题已解决 |
| 18 | `python -m optimization.agent.trigger --mark-wontfix <hash>` | - | 标记某问题无需处理 |
| 19 | `python -m optimization.agent.daily_benchmark_guard` | `--check` | 每晚全量 benchmark 守护（`--check` 只读） |

> `scripts/service.sh`、`scripts/restart_8000.sh` / `restart_8001.sh` / `restart_8002.sh`、`scripts/kbtool` 为上述命令的 shell 包装；`scripts/release_gate.sh`、`scripts/e2e_browser.sh`、`scripts/api_8001.sh`、`scripts/api_8002.sh` 为发布门禁 / E2E / 端口探活脚本。

---

## 1. 运维 CLI：`cli.service`

**入口**：`cli/service.py::main`（等价 `scripts/service.sh`）
**定位**：跨平台服务管理，使用 PID 文件 + socket 探活 + HTTP `/health`，不依赖 lsof/pkill。

### 服务定义

| profile | 端口 | 启动入口 | 日志 | PID |
| :--- | :--- | :--- | :--- | :--- |
| prod | 8000 | `server.py` | `logs/server_8000.log` | `logs/pids/server_8000.pid` |
| experiment | 8001 | `server_auto.py` | `logs/server_8001.log` | `logs/pids/server_8001.pid` |
| test | 8002 | `server_v3.py` | `logs/server_8002.log` | `logs/pids/server_8002.pid` |
| daemon | - | `-m optimization.agent.trigger --daemon` | `logs/daemon.log` | `logs/pids/daemon.pid` |

### 参数

| 参数 | 类型 | 默认 | 说明 |
| :--- | :--- | :--- | :--- |
| `command` | 位置参数 | 必填 | `start` / `stop` / `restart` / `status` / `health` |
| `--skip-daemon` | flag | false | `start`/`restart` 时不启动自演进守护进程 |
| `--no-wait` | flag | false | 不等待健康检查 |
| `--wait` | float | 20.0 | 健康检查超时秒数 |

### 输出

标准输出文本（非 JSON）：各服务 `port/profile/状态/端口/PID`、健康检查结果 JSON 等。退出码：`health` 全部可达返回 0，否则 1；其余返回 0。

---

## 2. 工具 CLI：`cli.kbtool`

**入口**：`cli/kbtool.py::main`（等价 `scripts/kbtool`）
**复用实现**：`optimization/agent/mcp_tools.py`

### 各子命令参数与输出

#### verify — 单题快速验证

| 参数 | 类型 | 默认 | 说明 |
| :--- | :--- | :--- | :--- |
| `question` | 位置参数 | 必填 | 测试问题 |
| `--port` | int | 8001 | 目标端口 |
| `--times` | int | 2 | 评分次数（取均值） |

输出（JSON）：

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| question | string | 问题 |
| answer | string | RAG 答案 |
| score | number | `--times` 次评分均值（2 位小数） |
| scores_raw | Array\<number\> | 每次的原始分 |
| reason | string | 理由（去重合并） |
| strengths | Array\<string\> | 优点（最多 5） |
| weaknesses | Array\<string\> | 不足（最多 5） |
| passed | boolean | `score >= 6` |
| port | integer | 目标端口 |

#### test — 向 RAG 发问

| 参数 | 类型 | 默认 | 说明 |
| :--- | :--- | :--- | :--- |
| `question` | 位置参数 | 必填 | 测试问题 |
| `--port` | int | 8001 | 目标端口 |

输出：`{question, answer, sources: Array<Source>, port}`（调用 `POST /ask_smart`，`stateless=true`）。

#### score — 对问答对打分

| 参数 | 类型 | 默认 | 说明 |
| :--- | :--- | :--- | :--- |
| `--question` | string | 必填 | 问题 |
| `--answer` | string | 必填 | 答案 |

输出（`optimization.utils.scorer.score_answer`）：`{question, answer, score, reason, strengths, weaknesses, suggestion}`；失败返回 `null`。

#### history — 查看优化历史

| 参数 | 类型 | 默认 | 说明 |
| :--- | :--- | :--- | :--- |
| `--n` | int | 10 | 最近 N 条 |

输出：`Array<object>`，每项来自 `auto_optimization/logs/optimization_history.jsonl`（字段见 `trigger._history_entry`：`ts`、`question`、`question_hash`、`status`、`final_score`、`attempts`、`score_history`、`changes_summary`、`root_cause`、`suggestion`、`synced`）。

#### scores — 查历史评分记录

| 参数 | 类型 | 默认 | 说明 |
| :--- | :--- | :--- | :--- |
| `--min` | float | null | 最低分 |
| `--max` | float | null | 最高分 |
| `--limit` | int | 50 | 条数上限 |

输出：`analytics.archive.query_scores(...)` 返回的记录列表。

#### benchmark — 全量 / 抽样 benchmark

| 参数 | 类型 | 默认 | 说明 |
| :--- | :--- | :--- | :--- |
| `--port` | int | 8000 | 目标端口 |
| `--sample` | int | null | 提供则走抽样模式（每档至少 1 条 + 随机补足） |

全量输出（`run_benchmark`）：`{total, avg, regressed: Array, results: Array<{question,tier,score,baseline,delta,answer,live,passed}>, port}`。
抽样输出（`run_benchmark_sample`）：`{n, results: Array<{question,tier,score}>, port}`。

---

## 3. 自迭代调度：`optimization.agent.trigger`

**入口**：`optimization/agent/trigger.py::main`
**配置**：`auto_optimization/config.yaml`
**状态文件**：`auto_optimization/logs/` 下的 `optimization_history.jsonl`、`optimization_failures.jsonl`、`daily_optimizations.jsonl`、`pending_queue.json`、`suppressed_questions.json`、`pending_revalidation.json`、`.running_lock`

### 参数

| 参数 | 类型 | 说明 |
| :--- | :--- | :--- |
| `--incident <file>` | string | 读取一个低分事件 JSON 并处理 |
| `--process-queue` | flag | 处理积压队列 |
| `--daily-patrol` | flag | 每日巡检（扫描 SQLite 低分评估入队） |
| `--daemon` | flag | 常驻守护进程 |
| `--list-failures` | flag | 打印 `pending_review` 失败记录（JSON） |
| `--mark-resolved <hash>` | string | 将指定 `question_hash` 标记为 `resolved` |
| `--mark-wontfix <hash>` | string | 将指定 `question_hash` 标记为 `wont_fix` |

### incident 输入结构（`--incident`）

| 字段名 | 类型 | 必填 | 说明 |
| :--- | :--- | :--- | :--- |
| question | string | 是 | 低分问题 |
| score | number | 否 | 评分 |
| reason | string | 否 | 低分原因 |
| answer | string | 否 | 原答案 |
| user_id | string | 否 | 触发用户（默认 `local`） |
| affected_users | Array\<string\> | 否 | 受影响用户列表 |
| triggered_at | string | 否 | 触发时间 |

### 主要输出

- `--list-failures`：失败记录 JSON 数组（`timestamp`、`question`、`question_hash`、`original_score`、`failure_type`、`status`、`score_history`、`agent_diagnosis`、`suggested_action`、`suppressed_until`）。
- 其余命令：写日志与状态文件，标准输出运行日志文本；`--daily-patrol` 返回 `{low, pending_review}`（仅内部函数返回，CLI 不打印 JSON）。

---

## 4. 全量守护：`optimization.agent.daily_benchmark_guard`

**入口**：`optimization/agent/daily_benchmark_guard.py::main`
**参数**

| 参数 | 类型 | 说明 |
| :--- | :--- | :--- |
| `--check` | flag | 只读模式：跑全量 benchmark 输出报告，不刷新基线、不回滚 |

**行为**：读取 `auto_optimization/benchmark/benchmark_set.json`，逐题调用 8000 `/ask_smart` 并评分，对比基线；明显回退则回滚当日首个稳定 overrides 备份并写 `pending_revalidation.json`，否则刷新基线。输出为日志文本。

---

## 5. 应用服务 / 端口接口

以下为 HTTP 层注入的用例接口（组合根 `bootstrap.py` 装配），供内部调用与扩展。

### AssistantService（单轮用例门面）

**定义**：`qa/assistant.py::AssistantService`

```python
def answer(self, question: str, options: AnswerOptions | None = None,
           *, mode: AnswerMode = AnswerMode.WORKFLOW) -> Answer
```

- 入参 `AnswerOptions`：`rewrite`、`raw_question`、`entities`、`doc_boost`、`repeat_ids`、`repeat_penalty`、`history`、`summary`、`disco`、`mode`、`top_k`、`intent_hint`、`multiturn`。
- `mode=agent` 抛 `model_unavailable`。
- 出参 `Answer`（见下）。

### Answer（内部核心出参）

| 字段名 | 类型 | 说明 |
| :--- | :--- | :--- |
| text | string | 答案文本 |
| sources | tuple\<Source\> | 来源 |
| evidence | tuple\<Evidence\> | 证据（`evidence_id`、`chunk`、`score`、`rank`） |
| citations | CitationCheck | 引用校验 |
| followups | tuple\<string\> | 建议追问 |
| trace | tuple\<TraceEvent\> | 领域轨迹事件 |
| memory | MemoryStats | 内存/上下文统计 |

`Chunk` 字段：`chunk_id`、`doc_path`、`title`、`kind`（summary/detail）、`text`、`tags`、`created`、`metadata`。

### ChatService（多轮用例）

**定义**：`qa/multiturn.py::ChatService`

```python
def chat(self, question, llm, session_id=None, history=None, summary="",
         entities=None, use_rewrite=True, channel=0, rewrite_mode="auto") -> ChatResult
```

`ChatResult` 字段：`question`、`answer`（`Answer`）、`session_id`、`turn_id`、`resolved_query`、`intent`、`confidence`、`flags`（`map<string,int>`）、`citations`（tuple\<Citation\>）、`latency_ms`。

### DiscoService（话语分析问答）

**定义**：`qa/disco.py::DiscoService`

```python
def answer(self, question: str) -> DiscoResult
```

`DiscoResult` 字段：`answer`（`Answer`）、`disco`（`{trees, graph, outline}`，失败降级为空串）。

### RagPipeline（检索 + 生成流水线）

**定义**：`qa/pipeline.py::RagPipeline`

| 方法 | 入参 | 出参 |
| :--- | :--- | :--- |
| `answer(question, options)` | question: str；options: AnswerOptions | `Answer` |
| `retrieve(question, options)` | 同上 | `SearchResult`（`hits`、`degraded`、`reason`、`bm25_hits`、`semantic_hits`、`rewrite_hits`、各阶段计数、`trace`） |
| `expand(search)` | search: SearchResult | `list[Chunk]` |
| `generate(question, search, options, resolved_query, prefix_trace)` | 同上 | `Answer` |

### RetrievalService（混合检索）

**定义**：`retrieval/service.py::RetrievalService.search(question, *, raw_question, entity_terms, doc_boost, repeat_ids, repeat_penalty, use_rewrite) -> SearchResult`

### IndexService（索引生命周期）

**定义**：`ingestion/index_service.py::IndexService`

| 方法/属性 | 入参 | 出参 |
| :--- | :--- | :--- |
| `load()` | - | `bool`（是否成功加载持久化快照） |
| `rebuild(background=True)` | background: bool | `None`（后台线程或同步重建） |
| `current()` | - | `IndexSnapshot`（未就绪抛 `IndexNotReady`） |
| `status` | - | `IndexStatus` |
| `error` | - | `str | None` |
| `progress` | - | `ReindexProgress` |
| `wait(timeout=None)` | timeout: float | `bool`（后台线程是否结束） |

### AnalyticsService（评估 / 访问门面）

**定义**：`analytics/service.py::AnalyticsService`

| 方法 | 入参 | 出参 |
| :--- | :--- | :--- |
| `stats()` | - | `{total, avg, grades, trend}` |
| `history(limit=50, min_total=None, max_total=None, offset=0, keyword=None)` | 分页/过滤 | `list[EvalRecord]` |
| `visits(limit=50, offset=0, kind=None, keyword=None)` | 分页/过滤 | `list[VisitRecord]` |
| `visit_stats()` | - | `{total, by_kind, today, avg_latency_ms, max_latency_ms, errors, trend}` |
| `record_visit(**kwargs)` | kind/... | `None` |

### SqliteSessionRepository（会话仓储，端口 `SessionRepository`）

**定义**：`infra/sqlite_sessions.py::SqliteSessionRepository`

主要方法：`migrate()`、`get(session_id)`、`get_or_create(session_id, channel)`、`create(channel, title, session_id)`、`list_sessions(limit, offset, channel)`、`rename(session_id, title)`、`reset(session_id)`、`delete(session_id)`、`append_turn(turn)`、`window(session_id, turns)`、`messages(session_id, limit)`、`entities(session_id, limit)`、`upsert_entities(...)`、`delete_entities(...)`、`prune_entities(...)`、`record_trace(session_id, turn_id, payload)`、`traces(session_id, limit)`、`export_markdown(session_id)`、`purge(...)`、`stats(channel, days)`。

### OverridesStore（运行期参数/规则）

**定义**：`config/overrides.py::OverridesStore`

| 方法 | 入参 | 出参 |
| :--- | :--- | :--- |
| `param(name, default)` | 参数名、默认值 | 生效参数值 |
| `prompt_rule()` | - | 自动注入的补充规则文本（可空） |

`bootstrap.get_param(name, default)` 与 `bootstrap.effective_prompt()` 为运行期唯一读取点。
