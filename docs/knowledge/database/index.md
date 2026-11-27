# 数据模型清单

> 生成时间：2026-11-27
> 数据表总数：7 张
> 扫描依据：本服务为 Python 服务，使用 SQLite 直连持久化（`sqlite3` + 内嵌 DDL）。表结构以 <code>infra/sqlite_sessions.py</code> 与 <code>infra/sqlite_analytics.py</code> 中的 <code>CREATE TABLE</code> 语句为准，数据源路径由 <code>config/settings.py</code> 的 <code>RAG_SESSION_DB</code> / <code>RAG_EVAL_DB</code> 配置。
> 存储形态：2 个独立 SQLite 数据库文件（`sessions.db`、`analytics.db`），无 MySQL / PostgreSQL 等外部数据库，无分库分表。

## 1. 表清单总览

| 序号 | 表名 | 中文名称 | 核心字段 | 分库分表 | 数据源 | 所属模块 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | schema_version | 数据库模式版本表 | version, applied_at | 无 | sessions.db | 会话 |
| 2 | sessions | 会话表 | session_id, channel, title, turn_count, summary | 无 | sessions.db | 会话 |
| 3 | messages | 会话消息表 | id, session_id, turn_id, role, content, intent | 无 | sessions.db | 会话 |
| 4 | session_entities | 会话实体表 | session_id, entity_name, hits, last_turn | 无 | sessions.db | 会话 |
| 5 | turn_traces | 轮次轨迹表 | id, session_id, turn_id, intent, confidence, latency_ms | 无 | sessions.db | 会话 |
| 6 | eval_records | 评估记录表 | id, ts, question, total, accuracy, source_support | 无 | analytics.db | 评估分析 |
| 7 | visit_records | 访问记录表 | id, ts, kind, path, question, endpoint, status | 无 | analytics.db | 评估分析 |

## 2. 表字段详情

### 2.1 schema_version（数据库模式版本表）

| 字段名 | 数据类型 | 允许为空 | 默认值 | 字段含义 | 枚举值说明 |
| :--- | :--- | :---: | :--- | :--- | :--- |
| version | INTEGER | 否 | - | 模式版本号（主键，当前仅写入 1） | 1:当前模式版本 |
| applied_at | TEXT | 否 | - | 版本应用时间（`YYYY-MM-DDTHH:MM:SS`） | - |

> 说明：`migrate()` 使用 `INSERT OR IGNORE INTO schema_version(version, applied_at) VALUES (1, ...)` 写入，当前代码中没有版本 2 及以上的迁移分支。<!-- TODO: 待确认：历史库中是否可能存在其他 version 记录 -->

**索引**

| 索引名 | 类型 | 字段 | 说明 |
| :--- | :--- | :--- | :--- |
| PRIMARY | 主键 | version | - |

---

### 2.2 sessions（会话表）

| 字段名 | 数据类型 | 允许为空 | 默认值 | 字段含义 | 枚举值说明 |
| :--- | :--- | :---: | :--- | :--- | :--- |
| session_id | TEXT | 否 | - | 会话ID（主键，格式 `ses_` + 12 位 hex 或调用方传入，需匹配 `^[A-Za-z0-9_-]{1,64}$`） | - |
| channel | INTEGER | 否 | 0 | 渠道/部署端口标识 | 8000:prod 线上、8001:experiment 自迭代试验、8002:test 人工测试、0:未指定（默认） |
| title | TEXT | 是 | '' （空串） | 会话标题（写入时截断至 80 字符，缺省取首问截断） | - |
| summary | TEXT | 是 | '' （空串） | 滚动摘要文本 | - |
| summary_upto_turn | INTEGER | 是 | 0 | 摘要已覆盖到的轮次号 | - |
| summary_tokens | INTEGER | 是 | 0 | 摘要文本 token 估算值 | - |
| turn_count | INTEGER | 是 | 0 | 当前会话累计轮次（自增计数） | - |
| created_at | TEXT | 否 | - | 创建时间（`YYYY-MM-DDTHH:MM:SS`） | - |
| updated_at | TEXT | 否 | - | 最后更新时间（`YYYY-MM-DDTHH:MM:SS`） | - |

> 枚举值说明：`channel` 取值来源于 `config/profiles.py`（channel 即部署端口号），默认 0 表示未显式指定渠道。

**索引**

| 索引名 | 类型 | 字段 | 说明 |
| :--- | :--- | :--- | :--- |
| PRIMARY | 主键 | session_id | - |
| idx_sessions_updated | 普通索引 | updated_at | 会话列表按更新时间倒序、过期清理 |

---

### 2.3 messages（会话消息表）

| 字段名 | 数据类型 | 允许为空 | 默认值 | 字段含义 | 枚举值说明 |
| :--- | :--- | :---: | :--- | :--- | :--- |
| id | INTEGER | 否 | 自增（AUTOINCREMENT） | 自增主键 | - |
| session_id | TEXT | 否 | - | 所属会话ID（逻辑关联 sessions.session_id，未声明外键约束） | - |
| turn_id | INTEGER | 否 | - | 会话内轮次号（等于写入时的 sessions.turn_count） | - |
| role | TEXT | 否 | - | 消息角色 | user:用户提问、assistant:助手回答 |
| content | TEXT | 否 | - | 消息正文 | - |
| resolved_query | TEXT | 是 | NULL | 改写后的检索查询（仅 user 行写入） | - |
| intent | TEXT | 是 | NULL | 识别到的用户意图（仅 user 行写入） | new_topic:新话题、follow_up:追问、correction:纠正、comparison:对比、clarification:澄清、meta:元问题、chitchat:闲聊 |
| citations_json | TEXT | 是 | NULL | 引用列表 JSON 数组，元素为 `{id,title,doc_path,chunk_id}`（仅 assistant 行写入） | - |
| evidence_json | TEXT | 是 | NULL | 命中证据 chunk_id 的 JSON 数组（仅 assistant 行写入） | - |
| created_at | TEXT | 否 | - | 创建时间（`YYYY-MM-DDTHH:MM:SS`） | - |

> 枚举值说明：`role` 由写入逻辑固定为 `user` / `assistant`；`intent` 取值来自 `domain.models.Intent`。

**索引**

| 索引名 | 类型 | 字段 | 说明 |
| :--- | :--- | :--- | :--- |
| PRIMARY | 主键 | id | - |
| idx_messages_turn | 唯一索引 | session_id, turn_id, role | 同一会话同一轮次同一角色仅一行 |
| idx_messages_session | 普通索引 | session_id, turn_id | 按会话与轮次顺序读取窗口/消息列表 |

---

### 2.4 session_entities（会话实体表）

| 字段名 | 数据类型 | 允许为空 | 默认值 | 字段含义 | 枚举值说明 |
| :--- | :--- | :---: | :--- | :--- | :--- |
| session_id | TEXT | 否 | - | 所属会话ID（联合主键，逻辑关联 sessions.session_id） | - |
| entity_name | TEXT | 否 | - | 实体名称（联合主键，写入时截断至 80 字符） | - |
| doc_path | TEXT | 是 | '' （空串） | 实体关联的来源文档路径（写入时截断至 300 字符） | - |
| hits | INTEGER | 是 | 1 | 该实体在会话中的累计命中次数 | - |
| last_turn | INTEGER | 是 | - | 最近一次出现的轮次号 | - |

> 说明：写入使用 `ON CONFLICT(session_id, entity_name) DO UPDATE` 做 upsert（hits 累加、last_turn 更新、doc_path 非空时覆盖）。

**索引**

| 索引名 | 类型 | 字段 | 说明 |
| :--- | :--- | :--- | :--- |
| PRIMARY | 主键 | session_id, entity_name | 联合主键，保证会话内实体唯一 |

---

### 2.5 turn_traces（轮次轨迹表）

| 字段名 | 数据类型 | 允许为空 | 默认值 | 字段含义 | 枚举值说明 |
| :--- | :--- | :---: | :--- | :--- | :--- |
| id | INTEGER | 否 | 自增（AUTOINCREMENT） | 自增主键 | - |
| session_id | TEXT | 否 | - | 所属会话ID（逻辑关联 sessions.session_id，未声明外键约束） | - |
| turn_id | INTEGER | 否 | - | 轮次号（与 messages.turn_id 逻辑对应） | - |
| channel | INTEGER | 是 | NULL | 渠道/部署端口标识（同 sessions.channel） | 8000:prod 线上、8001:experiment 自迭代试验、8002:test 人工测试 |
| raw_query | TEXT | 是 | NULL | 用户原始问题 | - |
| resolved_query | TEXT | 是 | NULL | 改写后的检索查询 | - |
| intent | TEXT | 是 | NULL | 识别到的用户意图 | new_topic:新话题、follow_up:追问、correction:纠正、comparison:对比、clarification:澄清、meta:元问题、chitchat:闲聊 |
| confidence | REAL | 是 | NULL | 意图/改写置信度 | - |
| needs_clarification | INTEGER | 是 | 0 | 是否需要澄清 | 0:否、1:是 |
| rewrite_failed | INTEGER | 是 | 0 | 查询改写是否失败 | 0:否、1:是 |
| entities_json | TEXT | 是 | NULL | 识别实体列表 JSON 数组 | - |
| retrieved_json | TEXT | 是 | NULL | 检索结果 JSON 数组（含 chunk_id / doc_path / score 等） | - |
| prompt_tokens | INTEGER | 是 | NULL | 提示词 token 数 | - |
| completion_tokens | INTEGER | 是 | NULL | 生成 token 数 | - |
| latency_ms | INTEGER | 是 | NULL | 本轮耗时（毫秒） | - |
| answer_hash | TEXT | 是 | NULL | 回答内容哈希 | - |
| flags_json | TEXT | 是 | NULL | 运行标记 JSON 对象 | - |
| created_at | TEXT | 否 | - | 创建时间（`YYYY-MM-DDTHH:MM:SS`） | - |

> 枚举值说明：`intent` 取自 `domain.models.Intent`；`needs_clarification` / `rewrite_failed` 由布尔值转换写入（`1 if value else 0`）。

**索引**

| 索引名 | 类型 | 字段 | 说明 |
| :--- | :--- | :--- | :--- |
| PRIMARY | 主键 | id | - |
| idx_traces_session | 普通索引 | session_id, turn_id | 按会话/轮次读取轨迹 |
| idx_traces_ts | 普通索引 | created_at | 按时间清理过期轨迹 |

---

### 2.6 eval_records（评估记录表）

| 字段名 | 数据类型 | 允许为空 | 默认值 | 字段含义 | 枚举值说明 |
| :--- | :--- | :---: | :--- | :--- | :--- |
| id | INTEGER | 否 | 自增（AUTOINCREMENT） | 自增主键 | - |
| ts | TEXT | 否 | - | 评估时间（`YYYY-MM-DDTHH:MM:SS`） | - |
| question | TEXT | 否 | - | 问题原文 | - |
| answer | TEXT | 是 | NULL | 回答原文（写入时截断至 4000 字符） | - |
| total | REAL | 是 | NULL | 综合评分总分（0-10 分口径） | - |
| accuracy | REAL | 是 | NULL | 准确性维度得分 | - |
| relevance | REAL | 是 | NULL | 相关性维度得分 | - |
| completeness | REAL | 是 | NULL | 完整性维度得分 | - |
| clarity | REAL | 是 | NULL | 清晰度维度得分 | - |
| source_support | REAL | 是 | NULL | 来源支撑维度得分（写入来源为评分结果的 `sources` 维度） | - |
| reason | TEXT | 是 | NULL | 评分理由 | - |
| strengths | TEXT | 是 | NULL | 优点列表 JSON 数组文本 | - |
| weaknesses | TEXT | 是 | NULL | 缺点列表 JSON 数组文本 | - |
| suggestion | TEXT | 是 | NULL | 改进建议 | - |
| port | INTEGER | 是 | NULL | 产生该回答的服务端口 | 8000:prod、8001:experiment、8002:test |
| latency_ms | INTEGER | 是 | NULL | 回答耗时（毫秒） | - |

> 枚举值说明：评分维度分值为数值型，无固定枚举；统计时按 `total >= 8` 记为 good、`6 <= total < 8` 记为 mid、`total < 6` 记为 bad（`stats()` 中的分级，非表字段）。

**索引**

| 索引名 | 类型 | 字段 | 说明 |
| :--- | :--- | :--- | :--- |
| PRIMARY | 主键 | id | - |
| idx_eval_ts | 普通索引 | ts | 按时间统计趋势 |

---

### 2.7 visit_records（访问记录表）

| 字段名 | 数据类型 | 允许为空 | 默认值 | 字段含义 | 枚举值说明 |
| :--- | :--- | :---: | :--- | :--- | :--- |
| id | INTEGER | 否 | 自增（AUTOINCREMENT） | 自增主键 | - |
| ts | TEXT | 否 | - | 访问时间（`YYYY-MM-DDTHH:MM:SS`） | - |
| kind | TEXT | 否 | 'query' | 访问类型 | query:问答访问、page:页面访问 |
| path | TEXT | 是 | NULL | 页面路径（页面访问时记录） | - |
| question | TEXT | 是 | NULL | 提问内容（写入时截断至 500 字符） | - |
| endpoint | TEXT | 是 | NULL | 调用的接口路径 | - |
| n_sources | INTEGER | 是 | NULL | 本次回答引用的来源数量 | - |
| n_steps | INTEGER | 是 | NULL | 本次回答执行步骤数 | - |
| latency_ms | INTEGER | 是 | NULL | 耗时（毫秒） | - |
| status | TEXT | 是 | NULL（写入逻辑默认 'ok'） | 访问结果状态 | ok:成功；其他非 ok 值统一计入错误数 <!-- TODO: 待确认：非 ok 的具体取值 --> |
| port | INTEGER | 是 | NULL | 服务端口 | 8000:prod、8001:experiment、8002:test |

> 枚举值说明：`visits()` 仅接受 `kind` 为 `query` / `page` 的过滤；`visit_stats()` 以 `status != 'ok'` 统计错误数。过期数据由 `migrate()` 清理 90 天前记录（`DELETE FROM visit_records WHERE ts < date('now','-90 day')`）。

**索引**

| 索引名 | 类型 | 字段 | 说明 |
| :--- | :--- | :--- | :--- |
| PRIMARY | 主键 | id | - |
| idx_visit_ts | 普通索引 | ts | 按时间统计趋势 |
| idx_visit_kind | 普通索引 | kind | 按访问类型过滤/统计 |

---

## 3. 非关系型/文件存储（非数据库表，不计入表总数）

本服务除 SQLite 外还有文件形态的持久化，以下均不是数据库表，仅作事实说明，未纳入 ER 图。

| 存储对象 | 位置（默认） | 结构 | 说明 |
| :--- | :--- | :--- | :--- |
| chunks.json | `var/index/chunks.json` | JSON 数组，元素字段 `chunk_id`、`doc_path`、`title`、`type`（summary/detail）、`text`、`tags`、`created`、可选 `metadata` | 知识库分块快照 |
| embeddings.npy | `var/index/embeddings.npy` | NumPy 矩阵，行数与 chunks.json 行数一致 | 分块向量 |
| summary_index.json | `var/index/summary_index.json` | JSON 对象，`doc_path -> chunk_id` | 文档摘要块索引 |
| meta.json | `var/index/meta.json` | JSON 对象，含 `schema_version`（当前 2）、`n_chunks` 等 | 快照提交标记，最后写入 |
| qa_stats.jsonl | `qa_archive/stats/qa_stats.jsonl` | JSONL，逐行追加问答记录（ts/question/answer/sources/port/filepath 等） | 问答归档统计 |
| qa_auto_scores.json | `qa_archive/stats/qa_auto_scores.json` | JSON 对象，`问题md5 -> 评分记录` | 自动评分结果 |
| qa_labels.json | `qa_archive/stats/qa_labels.json` | JSON 对象，`问题md5 -> {label, score, ...}` | 看板标签，label 取值 low/mid/high |

> 文件存储路径可由 `RAG_INDEX_PATH` 与 `AIKB_QA_ARCHIVE_DIR` 覆盖。向量检索为进程内 NumPy 计算，未使用 Chroma / FAISS / Qdrant 等向量数据库。

---

*共计 7 张数据表*
