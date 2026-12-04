# Changelog

本文件记录项目所有值得让接手者知道的变更。
格式参照 Keep a Changelog 1.1.0：按版本分段，段内使用 Added / Changed / Fixed 等固定分组词。
本项目尚未对外发布版本，故以「阶段里程碑」代替发版号，首个可运行版本记为 0.1.0。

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
