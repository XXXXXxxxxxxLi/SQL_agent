# Changelog

本文件记录项目所有值得让接手者知道的变更。
格式参照 Keep a Changelog 1.1.0：按版本分段，段内使用 Added / Changed / Fixed 等固定分组词。
本项目尚未对外发布版本，故以「阶段里程碑」代替发版号，首个可运行版本记为 0.1.0。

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
