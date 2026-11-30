# data-qa-agent

中文自然语言 → 生成 SQL → 查询 PostgreSQL → 基于真实结果生成中文结论的**只读数据问答 Agent**。

> **当前状态（请先读这一段）**
> 项目已完成需求分析、结构设计、环境配置与版本管理（第 1–4 步）。
> **Agent 本体尚未实现**：`src/data_qa_agent/` 目前只有 `config.py`，还不能提问。
> 本文件是随实现持续更新的骨架，请勿把它当成「已可运行」的说明。

## 技术栈

| 层 | 选型 |
|---|---|
| LLM | DeepSeek（OpenAI 兼容接口） |
| Agent 框架 | LangChain 1.x：`create_agent` + middleware + checkpointer，底层 LangGraph |
| 数据库 | PostgreSQL 16（Docker Compose 本地部署） |
| 驱动 / 配置 | psycopg 3 / pydantic-settings |
| 运行环境 | Python ≥ 3.12；Windows 11 + PyCharm（PowerShell） |

## 目录结构

| 路径 | 职责 |
|---|---|
| `src/data_qa_agent/` | 包源码；`config.py` 已实现，`llm` / `tools` / `prompts` / `agent` / `cli` 待开发 |
| `scripts/` | `schema.sql`、`seed.sql`、`readonly_role.sql`、`init_db.py`、`smoke_test.py` |
| `docs/` | 需求、架构、环境配置三份文档 |
| `tests/` | `unit` / `integration` 占位 |
| `docker-compose.yml` | PostgreSQL 16 容器（含 healthcheck 与卷持久化） |
| `.env.example` | 配置模板；真实 `.env` 不入库 |

## 快速开始（PowerShell）

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

Copy-Item .env.example .env
# 编辑 .env：填入 DEEPSEEK_API_KEY，并按平台可用模型名设置 DEEPSEEK_MODEL

docker compose up -d --wait

# 只读角色只需创建一次；重复执行会报 role already exists
docker compose exec -T db psql -U agent_admin -d agent_bi -f /scripts/readonly_role.sql

.\.venv\Scripts\python.exe scripts/init_db.py      # 可重复执行：重建表 + 16 行示例数据
.\.venv\Scripts\python.exe scripts/smoke_test.py   # 双连接冒烟
```

冒烟预期三行 `[OK]`：只读连接可查询、只读连接写入被拒、管理连接 `current_user = agent_admin`。

## 示例库与验收基准

`customers` / `products` / `orders` 三表，16 笔订单（2023-03-15 ~ 2024-11-03）。
基准 D-1：2024 年各品类销售额 = 电子产品 3019.00 / 家居 581.00 / 图书 204.00。

## 安全约定

- `.env` 已被 `.gitignore` 排除，**绝不提交**；只提交 `.env.example` 模板。
- 两层护栏：数据库层 `agent_readonly` 角色（已落地，`DELETE` 会 `permission denied`）；应用层的只读 SQL 白名单将在第 5 步实现。
- 数据不足、结果为空或不足以支撑结论时，Agent 必须**拒答或追问，绝不编造数值**（需求 FR-7 / 验收场景 D-6）。
- `localdev123` 仅用于本地示例库，勿复用任何真实密码。

## 路线图

| 步骤 | 内容 | 状态 |
|---|---|---|
| 1–2 | 需求分析、结构设计 | 完成 |
| 3 | 环境配置（Docker + PG16 + 配置层） | 完成 |
| 4 | Git 版本管理、首次提交、GitHub | 完成 |
| 5 | 模块化开发：`llm` / `tools` / `prompts` / `agent` / `cli` | **下一步** |
| 6 | pytest 单测与集成测试、评测集 D-1~D-6 | 待办 |
| 7 | 文档交付与 CHANGELOG | 进行中（本文件） |
| 8 | 可选：FastAPI 服务化、结构化日志 | 待办 |

## 文档

- `docs/01_requirements.md` — 需求、FR/NFR 与验收基准
- `docs/02_architecture.md` — 目录蓝图、模块职责、依赖方向
- `docs/03_setup.md` — 环境配置逐步执行记录
