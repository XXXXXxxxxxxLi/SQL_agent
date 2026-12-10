# Changelog

本文件记录项目所有值得让接手者知道的变更。
格式参照 Keep a Changelog 1.1.0：按版本分段，段内使用 Added / Changed / Fixed 等固定分组词。
本项目尚未对外发布版本，故以「阶段里程碑」代替发版号，首个可运行版本记为 0.1.0。

## [0.3.0] - 2026-12-10

浏览器聊天窗口 + HTTP 边界加固：从「能被 curl 调用」变成「有界面、有门禁、可被浏览器安全调用」。业务逻辑（cli / agent / tools / db）一行未改。

### Added

- `web/chat.html`：纯原生 HTML / CSS / JS 静态聊天页，消息气泡、Enter 发送、loading、`thread_id` 续接与「新会话」按钮；访问密钥由用户输入、只存 `sessionStorage`，不写进可提交的静态文件；模型输出用 `textContent` 渲染防 XSS。
- `api/security.py`：`verify_api_key`（`X-API-Key` + `hmac.compare_digest` 常量时间比较、未配置时 fail-secure 拒绝所有 `/ask`）与 `RateLimiter`（按 IP 的 `deque` 滑动窗口、`threading.Lock` 线程安全、429 带 `Retry-After`）。
- `POST /ask` 通过 `dependencies=` 挂上**先限流、后认证**两道依赖（防无效 Key 无限试探）；`GET /health` 仍零依赖、不挂任何安全依赖，编排器在密钥未配置时也能探活。
- CORS 由 `*` 收紧为配置化明确白名单（`ALLOWED_ORIGINS`，逗号分隔）；`allow_headers` 显式放行 `X-API-Key`、`expose_headers` 放行 `Retry-After`，让浏览器预检与前端 429 提示真正可用。
- 三个新配置键 `API_ACCESS_KEY` / `RATE_LIMIT_PER_MINUTE` / `ALLOWED_ORIGINS` 全部外置到 `.env`；`.env.example` 追加模板项。
- `tests/unit/test_security.py`（11 例）与 `tests/integration/test_api.py` 扩充至 14 例：覆盖 401 三种成因、429、CORS 白名单 / 非白名单拦截、未配置 fail-secure，并用假时钟注入验证滑动窗口过期。全套 **63 passed**，`api/security.py` 覆盖率 100%。

### Changed

- 版本号 `0.2.0` → `0.3.0`（`pyproject.toml`、`src/data_qa_agent/__init__.py`、`api/app.py` 三处同步）。
- 调用 `/ask` 现在**必须**带 `X-API-Key`；未配置 `API_ACCESS_KEY` 时服务仍能启动、`/health` 正常，但 `/ask` 一律 401（fail-secure，不是静默放行）。
- 静态页必须用 `http://127.0.0.1:5500` 或 `http://localhost:5500` 打开（两者是不同 origin，均已列入白名单），不能双击 `file://`（origin 为 `null`）。

### Security

- 补上 9.1 遗留的三条边界：明确 origin 白名单替代 `*`、访问密钥认证、单 IP 每分钟限流。三者相互独立，任意一层失效不等于全盘失守；进程内限流只防单机滥用，多 worker / 生产环境仍需网关或 Redis。

> 端到端真调（本机 uvicorn + Docker PG + DeepSeek 一次调用）：`/health` 200；白名单预检 200 且放行 `X-API-Key`；非白名单预检 400 且无 `Access-Control-Allow-Origin`；无 Key / 错 Key 均 401；真实 `/ask` 200 且 D-1 = `3019.00 / 581.00 / 204.00`；第 11 次请求 429 并带 `Retry-After=58`。

## [0.2.0] - 2026-12-10

新增 HTTP 入口：把已可运行的 Agent 包成 FastAPI 服务，业务逻辑一行未改。

### Added

- FastAPI 服务化：`GET /health`（零外部依赖健康检查）与 `POST /ask`（中文提问 → 中文结论）。
- `api/schemas.py` 三个 Pydantic 契约模型（`AskRequest` / `AskResponse` / `HealthResponse`），请求校验与 OpenAPI 文档由框架自动生成。
- `api/app.py` 用 `@lru_cache` 懒单例复用 `build_agent()`：既保住 `MemorySaver` 的跨轮记忆，又让 `/health` 在缺 Key 时仍能启动；`thread_id` 缺省由 `uuid4()` 生成并随响应回传，调用方据此续接会话。
- 异常映射 503：下游异常转成 `HTTPException(status_code=503)`，`detail` 只放异常类型名、不回显 `str(exc)`，并明确「本次没有取到任何数据，不给出结论」（FR-7）。与工具边界的 `status=error` 构成纵深防御第二道。
- `tests/integration/test_api.py`：5 例离线集成测试，用 `TestClient` + `monkeypatch` Mock 掉 `get_agent`，覆盖 `/health`、`/ask` 200 与 `thread_id` 透传、422 请求校验、503 异常映射（含哨兵串不回显断言），不连库、不花 API 额度。

### Changed

- 版本号 `0.1.0` → `0.2.0`（`pyproject.toml`、`src/data_qa_agent/__init__.py`、`api/app.py` 三处同步）。加能力按 SemVer 进 MINOR，不是 PATCH。
- 运行时依赖新增 `fastapi`、`uvicorn`；开发依赖新增 `httpx`（`TestClient` 底层客户端，显式声明而非依赖传递依赖）。

## [0.1.0] - 2026-12-03

首个可运行版本：中文自然语言 → 只读 SQL → PostgreSQL → 中文结论的完整闭环。

### Added

- 只读 Text-to-SQL Agent：config / llm / db / tools / prompts / agent / cli 七个模块，支持多轮上下文。
- 两层只读护栏：应用层 validate_readonly 白名单 + 数据库层 agent_readonly 角色。
- 诚实边界（FR-7）：数据不足、结果为空或无法支撑结论时拒答或追问，绝不编造数值。
- Docker 本地 PostgreSQL 16 示例库：三张业务表、16 笔订单、一键重建脚本与只读角色。
- 离线单测 38 例（db / tools / prompts，三个模块覆盖率 100%）与可复跑评测脚本 eval_agent.py。
- 评测报告 docs/04_evaluation.md：黄金基线、逐题结果、只读基线与人工观察项。
- 需求、架构、环境配置三份文档与 README。

### Changed

- LLM 框架锁定 LangChain 1.x（原 0.3 规划）：改用 create_agent + MemorySaver，弃用已移除的 AgentExecutor。
- 工具返回契约从单一结果扩展为 ok / no_data / rejected / error 四态结构化信号。

### Fixed

- 工具异常冒泡留下孤儿 tool_calls 污染会话记忆：在工具边界统一翻译为 status=error，并补规则 7 禁止声称未发生的操作。
- 数据库不可用时等待过久：连接加 connect_timeout=3，失败秒级返回且不编造数据。
- NUMERIC / DATE 查询值无法 JSON 序列化：用 _json_default 把 Decimal 转字符串、日期转 ISO 格式。
- .env 相对当前工作目录读取失败：配置层改为基于 __file__ 的绝对路径。
