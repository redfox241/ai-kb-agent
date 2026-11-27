# ER 关系图

> 生成时间：2026-11-27
> 说明：本项目使用两个独立 SQLite 数据库文件（`sessions.db`、`analytics.db`）。DDL 未声明任何 `FOREIGN KEY` 约束，下图中的关联均为代码写入逻辑形成的逻辑关系，按业务模块分区展示，省略纯审计字段（created_at / updated_at 等）。

---

## 模块一：会话与多轮对话

**包含表**：sessions、messages、session_entities、turn_traces、schema_version

**关系说明**：
- `sessions` 1:N `messages`：一个会话包含多条用户/助手消息，通过 `session_id` 关联；同一 `(session_id, turn_id, role)` 唯一。
- `sessions` 1:N `session_entities`：会话内出现的实体累计表，通过 `session_id` 关联，`hits` 随出现次数累加。
- `sessions` 1:N `turn_traces`：每轮问答写一条轨迹，通过 `session_id` 关联。
- `messages` N:1 `turn_traces`：按 `(session_id, turn_id)` 逻辑对应同一轮（一轮通常为 2 条消息 + 1 条轨迹），无物理外键。
- `schema_version`：独立维护模式版本的元数据表，不参与业务关联。

```mermaid
erDiagram
    sessions ||--o{ messages : "session_id"
    sessions ||--o{ session_entities : "session_id"
    sessions ||--o{ turn_traces : "session_id"
    turn_traces ||--o{ messages : "session_id + turn_id"

    sessions {
        TEXT session_id PK "会话ID"
        INTEGER channel "8000prod 8001experiment 8002test 0未指定"
        TEXT title "会话标题"
        INTEGER turn_count "累计轮次"
        TEXT summary "滚动摘要"
    }
    messages {
        INTEGER id PK
        TEXT session_id FK "关联 sessions.session_id"
        INTEGER turn_id "会话内轮次号"
        TEXT role "user用户 assistant助手"
        TEXT content "消息正文"
        TEXT intent "new_topic/follow_up/correction/comparison/clarification/meta/chitchat"
    }
    session_entities {
        TEXT session_id PK "联合主键"
        TEXT entity_name PK "实体名"
        TEXT doc_path "来源文档路径"
        INTEGER hits "命中次数"
        INTEGER last_turn "最近出现轮次"
    }
    turn_traces {
        INTEGER id PK
        TEXT session_id FK "关联 sessions.session_id"
        INTEGER turn_id "轮次号"
        TEXT intent "意图枚举"
        REAL confidence "改写置信度"
        INTEGER needs_clarification "0否 1是"
        INTEGER rewrite_failed "0否 1是"
        INTEGER latency_ms "耗时毫秒"
    }
    schema_version {
        INTEGER version PK "模式版本，当前 1"
        TEXT applied_at "应用时间"
    }
```

---

## 模块二：评估与访问分析

**包含表**：eval_records、visit_records

**关系说明**：
- `eval_records` 与 `visit_records` 相互独立，均无外键，分别记录问答质量评估结果与访问事件。
- 两张表通过 `port`（部署端口）与 `ts`（时间）与其他模块形成弱关联，用于跨端统计，非数据库关系。
- `visit_records.kind` 区分问答访问（query）与页面访问（page）；评估记录不区分访问类型。

```mermaid
erDiagram
    eval_records {
        INTEGER id PK
        TEXT ts "评估时间"
        TEXT question "问题原文"
        REAL total "综合评分"
        REAL accuracy "准确性"
        REAL relevance "相关性"
        REAL completeness "完整性"
        REAL clarity "清晰度"
        REAL source_support "来源支撑"
        INTEGER port "8000prod 8001experiment 8002test"
    }
    visit_records {
        INTEGER id PK
        TEXT ts "访问时间"
        TEXT kind "query问答 page页面"
        TEXT path "页面路径"
        TEXT endpoint "接口路径"
        TEXT status "ok成功 其他=异常"
        INTEGER latency_ms "耗时毫秒"
        INTEGER port "服务端口"
    }
```

---

## 跨模块关联

**说明**：两个模块位于不同 SQLite 文件，DDL 中无外键约束；下表列出唯一的弱关联线索，不存在跨模块物理关联。

| 主表 | 关联表 | 关联字段 | 关系 | 跨模块含义 |
| :--- | :--- | :--- | :--- | :--- |
| sessions | eval_records | sessions.channel → eval_records.port（值域相同：8000/8001/8002） | 逻辑弱关联（非外键、跨库） | 按部署端口关联会话与评估记录，仅用于统计归属 |
| sessions | visit_records | sessions.channel → visit_records.port（值域相同：8000/8001/8002） | 逻辑弱关联（非外键、跨库） | 按部署端口关联会话与访问记录，仅用于统计归属 |
