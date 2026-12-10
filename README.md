# data-qa-agent

中文自然语言 → 生成 SQL → 查询 PostgreSQL → 基于真实结果生成中文结论的**只读数据问答 Agent**。

> **当前状态（请先读这一段）**
> 项目已完成第 1–8 步：需求分析、结构设计、环境配置、版本管理、模块化开发、测试评测、文档交付与 **FastAPI 服务化**。
> **两个入口，同一套业务逻辑**：命令行 `cli.py` 与 HTTP `api/app.py`（`GET /health` / `POST /ask`），都复用 `build_agent()`。
> **测试与评测已落地**：`tests/` 共 43 个离线测试全绿（`unit/` 38 例 + `integration/` 5 例，不连库、不花 API）；
> `scripts/eval_agent.py` 可复跑 D-1~D-6 与 E-1~E-5 评测集并生成 `docs/04_evaluation.md`。
> **交付包齐备**：`CHANGELOG.md`（`0.1.0` / `0.2.0`）、`docs/05_handover.md`（交接手册）、`LICENSE`（MIT）、`.gitattributes`（行尾治理）。
> 仍为可选项：结构化日志（FR-6），**不影响当前使用**。
> 接手维护请先读 `docs/05_handover.md`。本文件随实现持续更新。

## 技术栈

| 层 | 选型 |
|---|---|
| LLM | DeepSeek（`ChatOpenAI` OpenAI 兼容接入，模型名配置化） |
| Agent 框架 | LangChain 1.x：`create_agent` + `MemorySaver` checkpointer，底层 LangGraph |
| 数据库 | PostgreSQL 16（Docker Compose 本地部署） |
| 驱动 / 配置 | psycopg 3 / pydantic-settings |
| Web 层（第 8 步） | FastAPI + uvicorn + Pydantic；`TestClient` 进程内集成测试 |
| 测试（第 6 / 8 步） | pytest + `monkeypatch` 离线 Mock（43 passed：unit 38 + integration 5，不连库、不花 API） |
| 评测（第 6 步） | `scripts/eval_agent.py`：真 Agent 复跑评测集 + 独立 SQL 黄金答案交叉核对 |
| 运行环境 | Python ≥ 3.12；Windows 11 + PyCharm（PowerShell） |

## 目录结构

| 路径 | 职责 |
|---|---|
| `src/data_qa_agent/` | 包源码：`config` / `llm` / `db` / `tools` / `prompts` / `agent` / `cli` |
| `api/` | 第 8 步 HTTP 适配层：`schemas.py`（请求 / 响应契约）、`app.py`（`/health` + `/ask`） |
| `scripts/` | `schema.sql`、`seed.sql`、`readonly_role.sql`、`init_db.py`、`smoke_test.py`、4 个探针脚本、`eval_agent.py`（评测） |
| `docs/` | 需求、架构、环境配置、评测报告、交接手册五份文档 |
| `tests/` | `conftest.py` 假连接夹具 + `unit/` 三个测试文件（38 例）+ `integration/test_api.py`（5 例） |
| `CHANGELOG.md` | 按版本记录能力净变化（策展，非 `git log` 复制） |
| `LICENSE` / `.gitattributes` | MIT 许可证 / Git 行尾与文本判定规则 |
| `docker-compose.yml` | PostgreSQL 16 容器（含 healthcheck 与卷持久化） |
| `.env.example` | 配置模板；真实 `.env` 不入库 |

## 快速开始（PowerShell）

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

Copy-Item .env.example .env
# 编辑 .env：填入 DEEPSEEK_API_KEY，并按平台可用模型名设置 DEEPSEEK_MODEL。
# 注意：.env.example 里的模型名 / base_url 是占位值，与本机实测值略有差异，
#       见 docs/05_handover.md 第 5 节与附四；这不是故障，复制后按实际可用值改即可。

docker compose up -d --wait

# 只读角色只需创建一次；重复执行会报 role already exists
docker compose exec -T db psql -U agent_admin -d agent_bi -f /scripts/readonly_role.sql

.\.venv\Scripts\python.exe scripts/init_db.py      # 可重复执行：重建表 + 16 行示例数据
.\.venv\Scripts\python.exe scripts/smoke_test.py   # 双连接冒烟

.\.venv\Scripts\python.exe -m data_qa_agent.cli     # 入口一：交互式问答（输入 exit 退出）

# 入口二：HTTP 服务（另开一个终端）
.\.venv\Scripts\python.exe -m uvicorn api.app:app --host 127.0.0.1 --port 8000
#   GET  http://127.0.0.1:8000/health  → {"status":"ok"}
#   POST http://127.0.0.1:8000/ask     body {"question":"2024 年各品类销售额是多少？"}
#   响应里的 thread_id 原样传回下一轮，即可续接多轮会话

# 第 6 / 8 步：离线测试（不连库、不花 API）与可复跑评测（需 Docker 在线、真调 LLM）
.\.venv\Scripts\python.exe -m pytest tests/ -q
.\.venv\Scripts\python.exe scripts/eval_agent.py    # 生成 docs/04_evaluation.md
```

冒烟预期三行 `[OK]`：只读连接可查询、只读连接写入被拒、管理连接 `current_user = agent_admin`。

CLI 启动后可直接提问，第二轮会沿用上下文：

```
你 > 2024 年各品类的销售额分别是多少？
Agent > 2024 年各品类销售额：电子产品 3019.00，家居 581.00，图书 204.00。
你 > 那 2023 年呢？
Agent > 2023 年各品类销售额：电子产品 1444.00，家居 447.00，图书 204.00。
你 > exit
再见
```

## 示例库与验收基准

`customers` / `products` / `orders` 三表，16 笔订单（2023-03-15 ~ 2024-11-03）。

- 基准 D-1：2024 年各品类销售额 = 电子产品 3019.00 / 家居 581.00 / 图书 204.00。
- 基准 D-6：问「2022 年销售额同比如何」（库中无 2022 数据）→ 明确拒答 + 追问，答案中不得出现编造数字。

## 安全约定

- `.env` 已被 `.gitignore` 排除，**绝不提交**；只提交 `.env.example` 模板。
- 两层护栏：数据库层 `agent_readonly` 角色（`DELETE` 会 `permission denied`）；应用层 `db.validate_readonly` 只读白名单（已落地）。
- 工具异常在 `tools.py` 边界统一翻译成 `status=error` 的结构化结果，保证 `ToolMessage` 永远配对、会话状态不被污染；错误文本只含异常类型名，不含 DSN。
- HTTP 边界是第二道：`api/app.py` 把下游异常映射为 503，`detail` 只放异常类型名、不回显 `str(exc)`，并明确「不给出结论」。
- 数据不足、结果为空或不足以支撑结论时，Agent 必须**拒答或追问，绝不编造数值**（FR-7 / D-6）。
- `localdev123` 仅用于本地示例库，勿复用任何真实密码。

## 路线图

| 步骤 | 内容 | 状态 |
|---|---|---|
| 1–2 | 需求分析、结构设计 | 完成 |
| 3 | 环境配置（Docker + PG16 + 配置层） | 完成 |
| 4 | Git 版本管理、首次提交、GitHub | 完成 |
| 5 | 模块化开发：`llm` / `db` / `tools` / `prompts` / `agent` / `cli` | **完成** |
| 6 | pytest 单测（38 passed）、评测集 D-1~D-6 + E-1~E-5、`docs/04_evaluation.md` 报告 | **完成** |
| 7 | 文档交付：CHANGELOG、文档一致性体检、交接手册、`.gitattributes`、LICENSE | **完成** |
| 8 | FastAPI 服务化：`/health` / `/ask`、契约模型、5 例离线集成测试、文档同步至 `0.2.0` | **完成** |

> 结构化日志（FR-6）仍为可选项，未实现，见 `docs/05_handover.md` 第 5 节。

## 文档

- `docs/01_requirements.md` — 需求、FR/NFR、验收基准与第 6 步评测观察项
- `docs/02_architecture.md` — 目录蓝图、模块职责、依赖方向与实现偏差修订记录
- `docs/03_setup.md` — 环境配置逐步执行记录
- `docs/04_evaluation.md` — 第 6 步评测报告：黄金基线、逐题结果、只读基线与人工观察项
- `docs/05_handover.md` — **交付 / 交接手册**：系统边界、隐性耦合同步清单、已知边界、故障定位
- `CHANGELOG.md` — `0.1.0` / `0.2.0` 两段的 Added / Changed / Fixed（按「接手者会不会做不同决定」策展）

## 交付与接手

本项目已完成第 1–8 步，交付包里每个文件服务不同的读者：

| 文件 | 给谁看 | 回答什么问题 |
|---|---|---|
| `README.md` | 第一次拿到仓库的人 | 怎么在 5 分钟内跑起来 |
| `docs/05_handover.md` | **接手维护的人** | 边界在哪、改一处要连带改哪些、出事先查哪 |
| `docs/01_requirements.md` | 想知道「为什么做成这样」的人 | 需求、FR/NFR、验收基准 |
| `docs/02_architecture.md` | 想改结构的人 | 模块职责、依赖方向、蓝图与实现的偏差留痕 |
| `docs/03_setup.md` | 复现环境的人 | 第 3 步逐段执行记录与踩坑 |
| `docs/04_evaluation.md` | 评估质量的人 | 评测怎么跑、哪些是观察项 |
| `CHANGELOG.md` | 想知道版本差异的人 | 每个版本多了 / 变了 / 修好了什么 |
| `LICENSE` | 想复用代码的人 | 能不能用、有什么义务 |
| `.gitattributes` | Git（不给人读） | 行尾与文本 / 二进制怎么统一 |

推荐阅读顺序：`README.md` → `docs/05_handover.md` → `01_requirements.md` → `02_architecture.md` → `04_evaluation.md`。

> Windows PowerShell 5.1 读本仓库的 UTF-8 无 BOM 中文时需加 `-Encoding UTF8`（例如 `Get-Content -Encoding UTF8 CHANGELOG.md`）；文件本身是标准 UTF-8，**不要**为了迎合控制台去加 BOM。
