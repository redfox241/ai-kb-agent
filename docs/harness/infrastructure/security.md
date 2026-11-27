# 安全规范

> 技术栈：本地单租户 FastAPI 服务（无鉴权），密钥经环境变量注入
> 事实来源：`docs/knowledge/api/index.md`、`docs/knowledge/service-boundary.md`、`architecture.md`、`.env.example`、`.gitignore`
> 更新时间：2026-11-27

## 定位与信任边界

- 服务仅监听 `127.0.0.1`，定位本地单租户；**无鉴权、无多租户、无配额隔离**。
- 信任边界是“本机回环”；将监听地址改为对外或引入多调用方前，必须先补齐鉴权与租户隔离（变更需评审）。

## 配置与密钥

- 凭据通过环境变量注入：`LLM_API_KEY`、`OLLAMA_*` 端点等；`.env` 默认从宿主 `settings.json` 的 `env` 注入，
  生产密钥不落盘 `.env`。
- `.env` 已被 `.gitignore` 排除；禁止把真实密钥写入源码、示例、测试夹具或日志。
- `.env.example` 只含变量占位符；新增配置项同步补充示例（不含实际秘密）。
- 本机/内网请求需正确处理代理：`infra/paths.py` 为 localhost 追加 `NO_PROXY`。

## 输入校验

- 外部输入经 Pydantic DTO 校验（`api/schemas.py`），非法请求返回 422。
- 字符串限制长度、枚举校验合法值（如 `intent`、`kind`、`AnswerMode`）；数值按业务约定限制范围。
- 数据库访问使用参数化查询（`?` 占位符），禁止拼接外部输入（见 `database.md`）。
- OpenAI 兼容口要求 `messages` 最后一条为 `user`，否则 400。

## 日志脱敏

- 日志、错误响应与消息中不得包含 `LLM_API_KEY` 等密钥、访问令牌或未脱敏个人信息。
- 错误响应统一 `{"detail": {"error": "<code>"}}`，不泄露堆栈或内部路径给调用方。

## 依赖安全

- 依赖见 `requirements.txt` / `requirements-dev.txt`，均未固定版本、无锁文件。
<!-- TODO: 待确认：是否接入依赖漏洞扫描（pip-audit / Dependabot 等）；当前未配置 -->

## 验证

- 覆盖缺少身份（本服务当前匿名可访问）、非法输入（422）、枚举越界、参数化查询与日志脱敏。
- 任何新增鉴权/权限能力必须配套测试，不以“前端隐藏”“已登录”代替服务端校验。
