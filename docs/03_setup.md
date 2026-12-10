# 第 3 步 · 环境配置与依赖管理

| 项目 | 内容 |
|---|---|
| 版本 | v0.4（2026-12-10 第 9 步追加 HTTP 边界配置键） |
| 日期 | 2026-11-25 初稿 / 2026-12-04 回写 / 2026-12-10 两次同步 |
| 项目根 | `D:\pycharm\SQL_agent` |
| 状态 | **第 3 步全部完成**（3.1~3.5 均已实测通过）；本文件为执行记录，状态已按交付体检回写；9.3 新增配置键见第 8 节 |

## 1. 任务目标

让项目「可复现」：换台机器两条命令能装好；所有配置外置到 `.env`，密钥零入库；把 PostgreSQL 16 容器和示例库真正跑起来；最后用一份冒烟脚本同时验证 DeepSeek 与数据库两条连接。

## 2. 所需知识

| 知识点 | 一句话 | 本项目为什么需要 |
|---|---|---|
| 虚拟环境 venv | 每个项目独立的 Python 依赖沙箱 | 不污染系统 Python，换机器可重建 |
| PEP 621 `pyproject.toml` | 一个文件声明元数据 + 依赖 | 替代老式 `setup.py` / `requirements.txt`，现代标准 |
| 可编辑安装 `-e .` | 装包但源码改动立即生效 | 边写边测，不用反复重装 |
| src 布局声明 | `[tool.setuptools.packages.find] where = ["src"]` | 告诉构建工具去 `src` 找包（第 2 步 Q2 的答案） |
| 依赖分层 | runtime / dev 分开 | 生产环境不装 pytest |
| 12-factor 配置 | 配置放环境变量与 `.env` | 密钥不入库、换环境不改代码 |
| `pydantic-settings` | 带类型校验的配置对象 | 缺配置时启动即报错，而不是跑一半才炸 |
| Docker Compose | 一条命令起服务 + 卷持久化 | PG 16 可随时删库重建 |
| PG 角色与 GRANT | `CONNECT` / `USAGE` / `SELECT` / `DEFAULT PRIVILEGES` | 只读账号从数据库层兜底（NFR-2） |

## 3. 本步小段地图与完成状态

> 交付前回写（2026-12-04）：下表「状态」列原为「进行中 / 待办」，是第 3 步**当时**的任务卡快照。各段均已实测通过，现统一回写为完成，避免接手者误以为环境还没配好。

| 段 | 内容 | 产出 | 状态 |
|---|---|---|---|
| 3.1 | venv 验证 + `pyproject.toml` + 装依赖 | 可导入的包 | ✅ 完成（V-1 / V-2，实测版本见第 7 节） |
| 3.2 | `.env.example` / `.env` / `.gitignore` / `config.py` | 配置层 | ✅ 完成（V-3a~V-3d，见第 8 节实测） |
| 3.3 | `docker-compose.yml` 起 PG 16 + 连接验证 | 运行中的数据库 | ✅ 完成（V-4a~V-4d，PG 16.16 healthy） |
| 3.4 | `schema.sql` / `seed.sql` / 只读角色 / `init_db.py` | 3 张表 + 16 行数据 | ✅ 完成（V-5a~V-5m，重建幂等） |
| 3.5 | `smoke_test.py` 双连接冒烟 | 两个 ✅ | ✅ 完成（V-6a~V-6d） |

## 4. 第 3 步门禁（全部通过才进第 4 步）

| # | 验证项 | 判据 |
|---|---|---|
| V-1 | 依赖装好且版本明确 | `pip show langchain langchain-openai psycopg` 有输出，版本已记录 |
| V-2 | 包在任意路径可导入 | `python -c "import data_qa_agent; print(data_qa_agent.__file__)"` 指向 `src` 下 |
| V-3 | 配置可用且密钥不入库 | `settings` 读得到 4 个键；仓库里不含 `.env` 真实值 |
| V-4 | PG 容器在跑 | `docker ps` 显示 `postgres:16`，端口 5432 |
| V-5 | 示例库可查且只读生效 | `SELECT count(*) FROM orders` 返回预期行数；只读角色执行 `DELETE` 被拒 |
| V-6 | 双连接冒烟通过 | DeepSeek 回一句话 + PG 返回一行，两个 ✅ |

## 5. Windows / PyCharm 注意

**当前标准终端：PowerShell**（提示符为 `(.venv) PS D:\pycharm\SQL_agent>`，用户已成功激活 venv）。**后续所有命令默认给 PowerShell 写法**，必要时附 Git Bash 对照。

- venv 的可执行文件在 `.venv/Scripts/`，**不是** `bin/`。
- 路径分隔符：`/` 与 `\` 在 PowerShell 里都能用；`pip install -e ".[dev]"` 的引号两边都要保留。
- **管道 `|` 两边都有，但右边必须是当前 Shell 认识的命令**。`grep` / `find` / `touch` / `cat` 属 Unix 工具，PowerShell 里不存在，直接报 `CommandNotFoundException`。

### 命令对照（防同类报错）

| 用途 | Git Bash | PowerShell |
|---|---|---|
| 建多层目录 | `mkdir -p a/b` | `New-Item -ItemType Directory -Force -Path a\b` |
| 建空文件 | `touch a.py` | `New-Item -ItemType File -Force -Path a.py` |
| 列目录树 | `find src -type d \| sort` | `Get-ChildItem src -Recurse -Directory \| Select-Object -ExpandProperty FullName \| Sort-Object` |
| **过滤文本** | `... \| grep -E "^(Name\|Version)"` | `... \| Select-String -Pattern "^(Name\|Version)"` |
| 查看文件 | `cat a.txt` | `Get-Content a.txt` |
| 命令前缀赋值 | `PYTHONPATH=src python ...` | `$env:PYTHONPATH="src"; python ...` |
| 查包版本 | `pip show X \| grep ...` | `pip show X \| Select-String ...` |

**最稳的查版本方式**（不依赖任何 Shell 文本工具，跨平台一致）：

```powershell
./.venv/Scripts/python.exe -c "import importlib.metadata as m; [print(p, m.version(p)) for p in ['langchain','langchain-core','langchain-openai','langgraph','psycopg']]"
```

## 6. 执行记录（逐步追加）

| 日期 | 段 | 结果 |
|---|---|---|
| 2026-11-25 | 环境体检 | venv Python 3.12.3 / pip 25.1.1 / Git 2.55.0 / Docker 29.9.2 均可用 |
| 2026-11-25 | docs 对齐 | `01_requirements.md` / `02_architecture.md` 已复制进项目仓库 `docs/`，以 D 盘为唯一真相源 |
| 2026-11-25 | 3.1 | `pyproject.toml` 已落盘、依赖已装齐；实测版本见第 7 节；V-1 / V-2 通过 |
| 2026-11-25 | 3.1 复验 | `import data_qa_agent` → `D:\pycharm\SQL_agent\src\data_qa_agent\__init__.py`（`-e .` 生效，V-2 通过） |
| 2026-11-25 | 踩坑 | PowerShell 下 `pip show ... \| grep ...` 报 `CommandNotFoundException`；改用 `Select-String` / Python 查询，不影响安装结果 |
| 2026-11-25 | 终端定案 | 标准终端确定为 PowerShell，后续命令默认 PowerShell 写法 |
| 2026-12-04 | 交付前回写 | 3.2~3.5 各段均已完成，实测证据见第 8~15 节各节末尾括注；V-1~V-6 全绿 |

## 7. 版本决策修正（2026-11-25，用户提出）

### 起因

用户质疑 `langchain>=0.3` 是否过旧、是否该用 1.2。核实结果：**用户判断正确**。

### 事实核对

| 项 | 结论 |
|---|---|
| `>=0.3` 的语义 | 这是**下限**不是锁定；实测 pip 已装到 `langchain 1.5.2`，项目本来就在 1.x 上。但该写法容易误读，已改 |
| 1.0 GA | 2025-10-22，LangChain 与 LangGraph 同时 1.0，承诺 **2.0 前无破坏性变更** |
| 被移除的 API | `AgentExecutor` / `initialize_agent` / `create_tool_calling_agent` / `ConversationBufferMemory` → 迁到 `langchain-classic`，2026-12 彻底移除 |
| 新入口 | `from langchain.agents import create_agent`，底层跑 LangGraph，自带 ReAct 循环 |
| 调用方式 | `agent.invoke({"messages": [...]})`，结果取 `result["messages"][-1].content` |
| 多轮记忆 | `checkpointer=MemorySaver()` + `config={"configurable": {"thread_id": ...}}` |
| 工具定义 | `@tool` 装饰器，**docstring 就是工具说明**，描述不清会导致模型不调用 |
| 中间件 | `wrap_tool_call` 等钩子成为一等公民 —— 正好放 NFR-1 只读白名单与 NFR-5 耗时记录 |
| LCEL | 仍可用于线性链，但不再是 Agent 的默认写法 |

### 实测已装版本

```
langchain 1.5.2 / langchain-core 1.8.4 / langchain-openai 1.8.5
langgraph 1.2.24 / langgraph-checkpoint 4.3.2 / langgraph-prebuilt 1.1.3
psycopg 3.3.9 / pydantic-settings 2.16.3 / pytest 9.2.0 / python-dotenv 1.2.4
```

> 注：你说的「1.2」和实测的「1.5.2」是同一条 1.x 线。1.0 之后官方按语义化版本维护，`create_agent` 写法在 1.2 与 1.5 一致，按 1.x 学即可，不必追小版本。

### 修正动作

1. `pyproject.toml` 依赖改为 `>=1.5,<2`（核心四件套对齐实测环境；`<2` 是关键，防止未来 2.0 又把 API 改掉）。
2. **第 5 步按 1.x 重写**：`create_agent` + `@tool` + middleware + checkpointer，不再使用 `AgentExecutor` / `ConversationBufferMemory`。
3. 教学顺序：先用 `bind_tools` 手跑一轮看清 `tool_calls` 结构，再引入 `create_agent`，避免框架封装把底层藏住。

### 3.1 状态

已完成（实测）：`pyproject.toml` 已落盘、依赖已装齐、版本已记录，V-1 / V-2 通过。

## 8. 3.2 配置层（已完成）

### 配置契约（键名固定，代码只认这些名字）

| 键 | 必填 | 默认值 | 用途 |
|---|---|---|---|
| `DEEPSEEK_API_KEY` | 是 | 无 | DeepSeek 密钥，只放 `.env` |
| `DEEPSEEK_BASE_URL` | 否 | `https://api.deepseek.com` | OpenAI 兼容端点；本机实测用不带 `/v1` 的形式（5.0 冒烟通过），换写法以开放平台当前文档为准 |
| `DEEPSEEK_MODEL` | 否 | `deepseek-flash` | 配置化，换模型不改代码 |
| `DB_DSN` | 是 | 无 | PG 连接串；3.3 起容器、3.4 建只读角色按此值 |
| `API_ACCESS_KEY` | 否（但强烈建议） | `None` | 第 9 步：`POST /ask` 的 `X-API-Key`；**不配则 `/ask` 一律 401**（fail-secure），`GET /health` 不受影响 |
| `RATE_LIMIT_PER_MINUTE` | 否 | `10` | 第 9 步：单 IP 每分钟请求上限，超限 429 并带 `Retry-After`；进程内计数，重启清零 |
| `ALLOWED_ORIGINS` | 否 | `http://127.0.0.1:5500,http://localhost:5500` | 第 9 步：CORS 白名单，逗号分隔、**精确匹配**；`localhost` 与 `127.0.0.1` 是两个不同 origin |

> 9.3 追加说明（2026-12-10）：以上三键是第 9 步 HTTP 边界**新增**，不改动 3.2 当时拍板保留的 `DEEPSEEK_*` 两行模板值。`.env.example` 已同步追加模板项；本机 `.env` 用本地开发值，仍被 `.gitignore` 排除。静态页 `web/chat.html` 右上角要填与 `API_ACCESS_KEY` 一致的值；页面必须用 `http://127.0.0.1:5500` 或 `http://localhost:5500` 打开，`file://` 的 origin 是 `null`，不在白名单内。

### 安全底线

- `.env` 不进仓库（`.gitignore` 已排除）、不贴聊天、不写文档；`.env.example` 只放占位值，可安全提交。
- 验证时只打印密钥**长度**，不打印密钥本身；DSN 只打印布尔判断，不回显密码。
- 本地测试库密码 `localdev123` 仅用于 Docker 内 PG，不要复用真实密码。

### 段与验证

| 段 | 内容 | 验证 |
|---|---|---|
| 3.2-1 | `.env.example` / `.gitignore`（已由讲师建好） | `Test-Path .env.example`；`.gitignore` 含 `.env` 且含 `!.env.example` |
| 3.2-2 | `.env`（用户填真实 Key，讲师不代写） | `Test-Path .env`；`Select-String -Pattern "^DEEPSEEK_API_KEY"` 有输出 |
| 3.2-3 | `src/data_qa_agent/config.py`（用户逐行敲） | `from data_qa_agent.config import settings` 打印 model / base_url / KEY_LEN / DSN_OK |
| 3.2-4 | 缺配置失败演示（可选） | `Settings(_env_file=None)` 应抛 `ValidationError` |

### 3.2 门禁（全绿才进 3.3）

| # | 判据 |
|---|---|
| V-3a | 4 个配置键都能从 `settings` 读到 |
| V-3b | `.env` 存在但 `.gitignore` 已排除它 |
| V-3c | 缺必填键时**导入即报错**，不是运行到一半才炸 |
| V-3d | 密钥值从未出现在聊天、文档或仓库文件中 |

> 3.2 实测结果（12:01）：`config.py` 手敲正确；`.env` / `.env.example` / `.gitignore` 齐全；`Settings(_env_file=None)` 抛 `ValidationError`（`deepseek_api_key` / `db_dsn` 两个 `Field required`）→ V-3a~V-3d 全绿。

## 9. 3.3 起 PostgreSQL 16 容器（已完成）

### 目标

一条命令起本地 PG 16，验证宿主机可连通，为 3.4 建表与只读角色准备好空库。

### 配置一致性（必须与 `.env` 对齐）

| compose 值 | `.env` 对应值 | 说明 |
|---|---|---|
| `POSTGRES_DB: agent_bi` | `DB_DSN` 末尾 `/agent_bi` | 库名一致 |
| `POSTGRES_USER: agent_admin` | — | **管理员账号**，仅用于建表 / 建角色 |
| `POSTGRES_PASSWORD: localdev123` | `DB_DSN` 密码 | 一致 |
| 宿主端口 `5432` | `DB_DSN` 端口 | 一致；被占用时改左侧并同步改 DSN |
| 业务账号 `agent_readonly`（3.4 建） | `DB_DSN` 用户名 | 业务代码**只用只读账号** |

### 门禁（并入 V-4）

| # | 判据 |
|---|---|
| V-4a | `docker compose ps` 显示 db 状态为 healthy |
| V-4b | 容器内 `SELECT version()` 返回 PostgreSQL 16 |
| V-4c | 宿主机 Python 用 psycopg 能连上（admin 账号，仅连通性验证） |
| V-4d | `scripts/` 已只读挂载到容器 `/scripts`，3.4 可直接执行 SQL |

> 设计决策：3.3 的 compose **不挂载具体 SQL 文件**（3.4 才写），避免容器初始化时因文件不存在而失败；3.4 用 `docker compose exec -T db psql ... -f /scripts/schema.sql` 执行。

> 3.3 实测（12:16）：`docker compose ps` → `Up (healthy)`；`SELECT version()` → `PostgreSQL 16.16`；宿主机 psycopg → `HOST_CONNECT_OK= 1`；`/scripts` 已挂载（当前为空，3.4 写入 SQL）；角色列表目前仅 `agent_admin`（`rolsuper=t`）→ **V-4a~V-4d 全绿**。

## 10. 两个自检题的教学结论（3.3 附）

### Q1 · 为什么 `DB_DSN` 用 `agent_readonly` 而不是 `agent_admin`

- **账号决定权限，不决定数据**。两个账号连的是同一个库、同一批表，看到的完全一致；合并账号不会"丢数据"，丢的是**安全兜底**。
- 最小权限原则 / 纵深防御：LLM 生成的 SQL 是**不可信输入**。护栏 1 = 应用层只读白名单（第 5 步 middleware），护栏 2 = 数据库只读角色（3.4 建）。两层独立，任一层失效另一层仍挡得住。
- 实测证据：`agent_admin` 的 `rolsuper = t`，是**超级用户**，能 `DROP TABLE`、改系统表。业务代码用它，等于把管理员钥匙交给一个会写错 SQL 的模型。
- 分工：3.4 用 admin **建表 + 建角色**；之后业务代码一律用 `agent_readonly`。密钥泄漏时，只读账号最多让数据被读走，不至于被删库。

### Q2 · `--wait` 依赖的是 healthcheck，不是 timeout

- 依赖 **`healthcheck` 整块**，核心是 `test: ["CMD-SHELL", "pg_isready ..."]` 这行；`interval` / `timeout` / `retries` 只是检查节奏。
- `timeout: 3s` = 单次检查最多等 3 秒，超时算本次失败；`interval: 5s` 每 5 秒查一次；`retries: 10` 连续失败 10 次才判 unhealthy。
- 真实风险是**启动竞态**：`up -d` 返回只代表容器进程起来了，PG 首次 initdb 还要几秒；此刻执行 SQL 会报 `connection refused` 或 `the database system is starting up`。是**脚本执行失败**，不是"数据返回了但 Agent 没收到"（Agent 第 5 步才出现）。
- `docker compose ps` 里的 `(healthy)` 标签同样来自 healthcheck；生产编排器也靠它决定是否把流量转给实例。

### Windows 小坑（3.4 会用到）

- Git Bash 下 `docker compose exec -T db ls /scripts` 中的 `/scripts` 会被 MSYS 路径转换成宿主 Git 目录而找不到。用 `docker compose exec -T db sh -c "ls -la /scripts"` 规避；PowerShell 不做此转换。

## 11. 3.4-1 · schema.sql（已完成）

### 三张表

| 表 | 列 | 角色 |
|---|---|---|
| `customers` | `customer_id` PK / `customer_name` / `city` | 客户维度 |
| `products` | `product_id` PK / `product_name` / `category` / `unit_price` | 商品维度，`category` 供 `GROUP BY` |
| `orders` | `order_id` PK / `customer_id` FK / `product_id` FK / `quantity` / `amount` / `order_date` | 事实表，`amount` 为下单时金额快照 |

### 设计决策（逐条对应 DDL）

| 决策 | 理由 |
|---|---|
| 脚本开头 `DROP ... CASCADE` | 让示例库可重复重建；**仅限本地 Docker**，生产脚本绝不允许 |
| `SERIAL PRIMARY KEY` | PG 自增整数主键，自带 NOT NULL + UNIQUE（等价 MySQL `AUTO_INCREMENT`）；PG 也推荐 `GENERATED ... AS IDENTITY`，此处用 SERIAL 为易读 |
| `NUMERIC(10,2)` | 金额不用 FLOAT，避免浮点误差 |
| `CHECK` 约束 | 把数据校验放进数据库层，不靠应用代码自觉（呼应 Q1 纵深防御） |
| `REFERENCES` 外键 | 保证 JOIN 不会出现孤儿行 |
| `amount` 快照列 | 价格会调整，历史销售额必须用下单时金额；宁可冗余不重算 |
| `order_date DATE` | 用日期类型才能 `EXTRACT(YEAR FROM ...)`，PG 方言 |
| 三个索引 | `order_date`（按年筛选/同比）、`customer_id`（JOIN）、`category`（GROUP BY） |
| 全小写 snake_case | 避开 PG 大小写折叠坑，也是工程规范 |

### 3.4-1 门禁

| # | 判据 |
|---|---|
| V-5a | `psql -f /scripts/schema.sql` 无 ERROR |
| V-5b | `information_schema.columns` 能列出三张表的全部列 |
| V-5c | 外键与 CHECK 约束存在（可查 `pg_constraint`） |

> 3.4-1 实测（12:55）：`schema.sql` 992 B；`information_schema.columns` 返回 **13 行**；`pg_constraint` 返回 **8 条**（`p` 主键 3 / `f` 外键 2 / `c` CHECK 3）→ **V-5a~V-5c 全绿**。

## 12. 3.4-2 · seed.sql（已完成）

### 数据设计

| 表 | 行数 | 说明 |
|---|---|---|
| `customers` | 5 | 北京/上海/深圳/广州/杭州 |
| `products` | 6 | 3 个品类：电子产品 / 家居 / 图书 |
| `orders` | 16 | 2023 年 8 条 + 2024 年 8 条，覆盖各品类与各客户 |

`amount` 一律等于 `quantity × 下单时单价`（快照），不引用 `products.unit_price` 现算。

### 评测基准（第 6 步评测集直接复用）

| 场景 | 标准答案 |
|---|---|
| D-1 · 2024 各品类销售额 | 电子产品 **3019.00** / 家居 **581.00** / 图书 **204.00**（合计 3804.00） |
| D-2 · 销售额前三客户 | 张伟 1422.00 / 李娜 917.00 / 王强 874.00 |
| 2023 总销售额 | 2095.00（同比 +81.6%） |
| orders 行数 / 日期范围 | 16 / 2023-03-15 ~ 2024-11-03 |

### 3.4-2 门禁

| # | 判据 |
|---|---|
| V-5d | `seed.sql` 执行无 ERROR，`orders` 共 16 行 |
| V-5e | D-1 标准答案 SQL 返回上表三个数字 |

> 3.4-2 实测（13:48）：`INSERT 0 5 / 0 6 / 0 16`；`setval` 返回 5 / 6 / 16；orders 16 行、2023-03-15 ~ 2024-11-03；D-1 = `3019.00 / 581.00 / 204.00`（与基准一致）→ **V-5d / V-5e 全绿**。

## 13. setval 与 sequence（3.4-2 Q1 教学结论）

| 概念 | 说明 |
|---|---|
| `SERIAL` 本质 | 不是一种类型，是 `INTEGER` 列 + 一个 sequence 对象 + 默认值 `nextval('xxx_seq')`。实测 `column_default = nextval('customers_customer_id_seq'::regclass)` |
| 为什么需要 `setval` | 显式插入 `customer_id=1..5` 时提供了值，`DEFAULT nextval()` **不会被调用**，序列停在 1；下次自动插入拿到 1 → `duplicate key value violates unique constraint "customers_pkey"` |
| `setval(seq, 5)` | 把序列拨到 5，下次 `nextval` 返回 6。实测 `last_value=5, is_called=t` |
| 与索引无关 | 冲突来自**主键唯一约束** `customers_pkey`；`idx_orders_order_date` 是 orders 表上的查询加速索引，属于另一张表 |
| 与「新用户有没有订单」无关 | 只要往 customers 插一行就会分配主键 |

### 零副作用实验（可选，能亲眼看到报错）

```powershell
docker compose exec -T db psql -U agent_admin -d agent_bi -c "SELECT setval('customers_customer_id_seq', 1, false);"
docker compose exec -T db psql -U agent_admin -d agent_bi -c "INSERT INTO customers (customer_name, city) VALUES ('新客户','成都');"
docker compose exec -T db psql -U agent_admin -d agent_bi -c "SELECT setval('customers_customer_id_seq', (SELECT MAX(customer_id) FROM customers));"
```

第 1 行把序列拨回「从未使用」状态，第 2 行预期报主键冲突（**插入失败，不会留下脏数据**），第 3 行修复回 5。

### 从零讲起：玩具发号器实验（零副作用，已实测）

```sql
CREATE SEQUENCE demo_seq;                     -- 造一台独立的取号机
SELECT last_value, is_called FROM demo_seq;   -- 1 | f：还没发过号
SELECT nextval('demo_seq');                   -- 1：取号并推进
SELECT nextval('demo_seq');                   -- 2
SELECT last_value, is_called FROM demo_seq;   -- 2 | t
SELECT currval('demo_seq');                   -- 2：只看，不推进
SELECT setval('demo_seq', 10);                -- 手动把取号机拨到 10
SELECT nextval('demo_seq');                   -- 11
SELECT setval('demo_seq', 1, false);          -- 拨到 1，且标记「1 还没发过」
SELECT last_value, is_called FROM demo_seq;   -- 1 | f
SELECT nextval('demo_seq');                   -- 1（不是 2！）
DROP SEQUENCE demo_seq;
```

| 函数 | 作用 | 是否推进取号机 |
|---|---|---|
| `nextval` | 取下一个号 | 会 |
| `currval` | 查当前号（本会话取过号后才能用） | 不会 |
| `setval` | 手动把取号机拨到指定值 | 直接改状态 |

| `is_called` | 含义 | 下次 `nextval` |
|---|---|---|
| `t`（两参数 `setval` 默认） | 这个值**已经发过** | 当前值 + 1 |
| `f`（三参数传 `false`） | 这个值**还没发过** | 直接返回当前值 |

**一句话**：`SERIAL` = `INTEGER` 列 + 一台取号机 + `DEFAULT nextval()`；显式写 id 时 `DEFAULT` 不执行，取号机不知道有人插了 1~5；`setval` 就是把它拨回正确位置。

### 两个高频误解（14:09 实测纠正）

| 误解 | 实测结论 |
|---|---|
| `setval(seq, 5, false)` 之后 `nextval` 返回 1 | ❌ 返回 **5**。`false` 只把 `is_called` 改为 `f`，**不改变当前值**；当前值由第二参数决定。实测：`setval('q1_seq',5,false)` → `last_value=5, is_called=f` → `nextval=5` |
| 不写 id、让 PG 自动分配时仍需 `setval` | ❌ 不需要。每次插入都触发 `DEFAULT nextval()`，序列自动跟上。实测临时表插 3 行后 `last_value=3, is_called=t`，第 4 行自动拿到 `id=4` |
| 「万一表里已有数据」 | 本项目 `schema.sql` 开头 `DROP TABLE ... CASCADE` 是**全新重建**，序列随表重建，不存在残留数据 |

| 记忆口诀 | 下次 `nextval` |
|---|---|
| `setval(seq, N)` | **N + 1** |
| `setval(seq, N, false)` | **N** |

> 但「表里已有数据时要检查序列」这份谨慎在真实运维中完全成立，术语叫**序列漂移**：往已存在的表显式补历史 id、从外部导入数据、恢复备份后，序列可能落后于表内最大 id，需要 `setval` 或 `TRUNCATE ... RESTART IDENTITY` 修正。我们的 `seed.sql` 正属于「显式写 id」这一类，所以才需要那三行。

## 14. 3.4-3 · 只读角色（已完成）

### 五条语句的分工

| 语句 | 作用 |
|---|---|
| `CREATE ROLE ... LOGIN PASSWORD` | 建可登录角色；`LOGIN` 不可省，否则只是"组"不能连；密码必须与 `.env` 的 `DB_DSN` 一致 |
| `GRANT CONNECT ON DATABASE` | 库级大门：允许连到 `agent_bi` |
| `GRANT USAGE ON SCHEMA public` | 允许进入 / 看见 public schema；没有它，有表权限也找不到对象 |
| `GRANT SELECT ON ALL TABLES` | 给**当前已有**的表只读权限 |
| `ALTER DEFAULT PRIVILEGES` | 给**将来新建**的表自动授予 SELECT；只对执行该语句的角色（此处 `agent_admin`）之后创建的对象生效 |

> 脚本目前**只执行一次**；重复执行会报 `role "agent_readonly" already exists`，看到就说明已建好，直接跳到验证。3.4-4 的 `init_db.py` 会把它整合并做成幂等。

### 3.4-3 门禁

| # | 判据 |
|---|---|
| V-5f | `agent_readonly` 能跑 D-1，返回 3019 / 581 / 204（证明「账号不决定数据」） |
| V-5g | 宿主机用 `settings.db_dsn` 连通，`SELECT count(*) FROM orders` = 16 |
| V-5h | `has_table_privilege`：SELECT=t / INSERT=f / DELETE=f |
| V-5i | `DELETE` 被拒 `permission denied for table orders`，且 orders 仍 16 行 |
| V-5j | readonly 能查 `information_schema.columns`（第 5 步查表结构工具依赖） |

> 3.4-3 实测（14:21）：五条 SQL 全部成功；`settings.db_dsn` 宿主机 `READONLY_OK=16`；readonly 跑 D-1 = `3019/581/204`（与 admin 完全一致）；`DELETE` 报 `permission denied for table orders`；orders 仍 16 行。补齐：`has_table_privilege` = `t/f/f/f`；readonly 查 `information_schema.columns` = 13 列；角色表 `agent_admin(rolsuper=t)` 与 `agent_readonly(rolsuper=f)` 并存 → **V-5f~V-5j 全绿**。

## 15. 3.4-4 · init_db.py（已完成）

### 目标

一条命令重建示例库，且**可重复执行（幂等）**。

### 关键设计

| 决策 | 理由 |
|---|---|
| 只执行 `schema.sql` + `seed.sql` | 角色已由 3.4-3 建好；`schema.sql` 由 `agent_admin` 执行，因 `ALTER DEFAULT PRIVILEGES` 已生效，**新建的表自动带上 readonly 的 SELECT**，无需重新授权 —— 正是 3.4-3 Q2 的实证 |
| `Path(__file__).resolve().parent` | 脚本就在 `scripts/` 里，跨平台定位，不拼字符串路径 |
| `settings.db_dsn.replace(...)` | 复用配置、不硬编码密码；⚠️ 教学简化，生产环境管理员凭据应与业务配置隔离 |
| `read_text(encoding="utf-8")` | 显式编码 |
| 固定顺序 schema → seed | 先建表再灌数据 |

### 3.4-4 门禁

| # | 判据 |
|---|---|
| V-5k | `python scripts/init_db.py` 输出两行 `[OK]` + `orders = 16` |
| V-5l | 连续跑两次，`orders` 仍为 16（无数据累积） |
| V-5m | 重建后 readonly 仍能查、`DELETE` 仍被拒 |

## 附：交付前状态回写（2026-12-04，第 7 步 7.2）

本文件是第 3 步**当时的任务卡与执行记录**，不是实时状态看板。交付前审计发现「当时正确、现在过期」的表述，已就地修正并在此留痕：

| 原表述 | 问题 | 处理 |
|---|---|---|
| 表头「v0.1（进行中）」「3.1 进行中」 | 第 3 步早已整步完成 | 改为 v0.2 + 全部完成 |
| 第 3 节小段地图 3.2~3.5 标「待办」 | 会让接手者以为环境没配好 | 全部改「✅ 完成」并标注验证编号 |
| 第 8/9/11/12/14/15 节标题带「（进行中）」 | 同上 | 改「（已完成）」 |
| 第 6 节执行记录停在 3.1 | 记录不完整 | 追加一行汇总，明细以各节括注为准 |

> 原则：**历史记录不改写，状态表述要更新**。「某节当时在做什么」保留原文（那是有价值的过程证据），「现在处于什么状态」必须跟磁盘一致。真实交付里，接手者第一眼看的就是状态栏。

