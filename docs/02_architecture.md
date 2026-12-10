# 项目结构设计与脚手架 · 第 2 步

| 项目 | 内容 |
|---|---|
| 版本 | v0.6（2026-12-10 第 9 步前端 / 安全加固目录对齐） |
| 日期 | 2026-11-25 初稿 / 2026-12-02 两次修订 / 2026-12-04 交付回写 / 2026-12-10 两次同步 |
| 状态 | 第 1–8 步与第 9 步已落地；蓝图已与磁盘逐项对齐，差异见文末「附二 / 附三 / 附四 / 附五」 |
| 上游 | `docs/01_requirements.md` v0.9 |

## 1. 本步目标

把需求文档中的「运行时五层结构」翻译成「磁盘上的目录结构」，建立**空骨架**。本步不写任何业务逻辑代码，只回答一个问题：**哪一类代码应该放在哪个文件里，以及为什么。**

> 真实公司里这一步叫「技术方案设计 / 脚手架评审」。先定边界再写代码，是为了让后面 5、6 步的模块能独立开发、独立测试、独立替换。

## 2. 目录蓝图（标注每个文件的出生步骤）

```
项目根目录/
├── docker-compose.yml          # ✅ 第 3 步  PG 16 容器定义
├── pyproject.toml              # ✅ 第 3 步  依赖与项目元数据（src 布局在此声明，version 0.3.0）
├── .env.example                # ✅ 第 3 步  配置键名模板，无真实值（9.3 追加 3 个 HTTP 边界键）
├── .env                        # ✅ 第 3 步  本地真实配置（.gitignore 排除）
├── .gitignore                  # ✅ 第 4 步
├── .gitattributes              # ✅ 第 7 步  统一行尾与文本 / 二进制判定
├── LICENSE                     # ✅ 第 7 步  MIT 许可证
├── README.md                   # ✅ 第 4 步建骨架 / 5.5、6.5、7.3、8.4、9.3 五次更新
├── CHANGELOG.md                # ✅ 第 7 步 0.1.0 / 8.4 追加 0.2.0 / 9.3 追加 0.3.0
├── docs/
│   ├── 01_requirements.md      # ✅ 第 1 步（v0.9）
│   ├── 02_architecture.md      # ✅ 第 2 步（v0.6 已校正）
│   ├── 03_setup.md             # ✅ 第 3 步  环境搭建记录（v0.4）
│   ├── 04_evaluation.md        # ✅ 第 6 步  评测报告（eval_agent.py 生成）
│   └── 05_handover.md          # ✅ 第 7 步  交接手册（v1.2）
├── scripts/
│   ├── schema.sql              # ✅ 第 3 步  建表 DDL
│   ├── seed.sql                # ✅ 第 3 步  测试数据 + setval
│   ├── readonly_role.sql       # ✅ 第 3 步  只读角色（NFR-2）
│   ├── init_db.py              # ✅ 第 3 步  一条命令重建示例库
│   ├── smoke_test.py           # ✅ 第 3 步  双连接冒烟
│   ├── llm_smoke.py            # ✅ 5.0    LLM 连通性
│   ├── tool_call_probe.py      # ✅ 5.1    bind_tools 探针
│   ├── db_probe.py             # ✅ 5.2    db.py 回归
│   ├── agent_probe.py          # ✅ 5.4    D-1 / D-6 / 多轮冒烟
│   └── eval_agent.py           # ✅ 第 6 步  可复跑评测 + 生成 04_evaluation.md
├── src/
│   └── data_qa_agent/
│       ├── __init__.py         # ✅ 第 2 步  包标记 + 版本号
│       ├── config.py           # ✅ 第 3 步  pydantic-settings 配置层（9.3 加 3 个 HTTP 边界键）
│       ├── llm.py              # ✅ 5.1   模型层：ChatOpenAI 工厂 get_llm()
│       ├── db.py               # ✅ 5.2   数据层：只读白名单 + no_data 信号
│       ├── tools.py            # ✅ 5.3   能力层：1 个 @tool query_database
│       ├── prompts.py          # ✅ 5.4   提示层：表结构 + 七条行为规则
│       ├── agent.py            # ✅ 5.4   编排层：create_agent + MemorySaver
│       └── cli.py              # ✅ 5.5   交互层：命令行 REPL（exit 退出）
├── tests/
│   ├── __init__.py             # ✅ 第 2 步
│   ├── conftest.py             # ✅ 第 6 步  FakeConn / FakeCursor 假连接夹具
│   ├── unit/
│   │   ├── __init__.py         # ✅ 第 2 步
│   │   ├── test_db.py          # ✅ 第 6 步  14 例
│   │   ├── test_tools.py       # ✅ 第 6 步  9 例
│   │   ├── test_prompts.py     # ✅ 第 6 步  15 例
│   │   └── test_security.py    # ✅ 第 9 步  11 例（认证 + 限流滑窗）
│   └── integration/
│       ├── __init__.py         # ✅ 第 2 步
│       └── test_api.py         # ✅ 第 8 步  TestClient 离线集成测试（9.3 扩至 14 例）
├── api/
│   ├── __init__.py             # ✅ 第 8 步  包标记
│   ├── schemas.py              # ✅ 第 8 步  Pydantic 请求 / 响应契约
│   ├── app.py                  # ✅ 第 8 步  /health + /ask（9.3 加 CORS 白名单 + 安全依赖）
│   └── security.py             # ✅ 第 9 步  X-API-Key 认证 + 滑动窗口限流
└── web/
    └── chat.html               # ✅ 第 9 步  原生静态聊天页（不硬编码密钥）
```

> 目录是「长出来」的，不是一次建齐的。第 2 步只创建少量骨架，其余按需添加。**本蓝图已于 2026-12-04 交付前、2026-12-10 第 8 步收口时两次用 `git ls-files` 逐项对齐磁盘**：只画真实存在的文件，计划中但未产出的移入文末「计划中（未产出）」清单，逐条留痕见附三 / 附四。

## 3. 模块职责表（一个模块一件事）

| 文件 | 层 | 唯一职责 | 明确不负责 |
|---|---|---|---|
| `config.py` | 横切 | 读取并校验 `.env`，对外只暴露一个 `settings` 对象（9.3 加 `api_access_key` / `rate_limit_per_minute` / `allowed_origins`） | 不连数据库、不调模型 |
| `llm.py` | 模型层 | `get_llm()` 工厂，返回配置好的 `ChatOpenAI`（DeepSeek，`timeout=30`） | 不含业务提示词、不做模块级实例化 |
| `db.py` | 数据层 | 连接（`connect_timeout=3`）、`validate_readonly` 只读白名单、执行、返回 `QueryResult`（含 `no_data` 信号） | 不认识「Agent」「工具」「提示词」 |
| `tools.py` | 能力层 | 唯一 `@tool query_database`：调 `run_query`、归一化 `Decimal`/`date`、透传 `no_data`、把 `UnsafeSQLError` 翻成 `rejected`、其他异常翻成 `error`（保证 `ToolMessage` 永远存在） | 不生成 SQL、不调 LLM、不透露白名单细节与 DSN |
| `prompts.py` | 提示层 | `DB_SCHEMA`（三表结构 + 口径）+ `RULES`（七条行为规则，含 FR-7 策略 C 与 `status=error` 处理）+ `SYSTEM_PROMPT` | 不发请求、不组装 Agent |
| `agent.py` | 编排层 | `build_agent()` 工厂：`create_agent(model, tools, system_prompt, checkpointer=MemorySaver())`，闭环工具调用四步 | 不写连接串、不做 SQL 校验（护栏在 `db.py`） |
| `cli.py` | 交互层 | REPL 循环、按 `thread_id` 复用会话、`exit` / `Ctrl+C` 退出、异常时明确报错且不给结论 | 不含任何业务逻辑 |
| `api/schemas.py` | HTTP 契约层 | 声明 `AskRequest` / `AskResponse` / `HealthResponse`，让 FastAPI 自动校验与生成 OpenAPI | 不含业务判断、不 import 任何项目模块 |
| `api/app.py` | HTTP 适配层 | `/health` 零依赖健康检查；`/ask` 把 HTTP 请求翻译成 `agent.invoke`，用 `@lru_cache` 懒单例复用 Agent、`uuid4()` 生成并回传 `thread_id`、异常映射 503；9.3 加 CORS 明确白名单并把限流 / 认证挂成 `dependencies` | 不重写业务逻辑、不回显 `str(exc)`、`/health` 不挂任何安全依赖、不触发外部依赖 |
| `api/security.py` | HTTP 边界层 | `verify_api_key`（`X-API-Key` 常量时间比较、未配置时 fail-secure）与 `RateLimiter`（按 IP 的 `deque` 滑动窗口、`threading.Lock`、429 带 `Retry-After`） | 不认识 Agent / SQL / 数据库；不把密钥明文交给前端 |
| `web/chat.html` | 浏览器客户端 | 原生静态页：消息气泡、Enter 发送、loading、`thread_id` 续接、401 / 429 / 503 分类提示；密钥由用户输入、只存 `sessionStorage` | 不含业务逻辑、不硬编码密钥、不引入框架 / CDN；模型输出用 `textContent` 防 XSS |
| `logging_conf.py` | 横切 | 统一日志格式与耗时记录 | **暂未实现**，FR-6 仍为可选项 |

## 4. 依赖方向（硬规则）

**箭头 = 谁 import 谁，只能从上往下，禁止反向。**

```
cli.py  →  agent.py  →  tools.py  →  db.py  →  PostgreSQL 16
             │  │         │            │
             │  │         └────────────┴──→ config.py（横切，所有层可 import）
             ├─→ llm.py
             └─→ prompts.py
```

> 第 8 步新增的 `api/app.py` 是与 `cli.py` **并列的第二个入口**：两者都只调 `build_agent()`，依赖方向没变，业务逻辑一行未改。这正是「先分层、后加入口」的回报。

> 第 9 步新增的 `api/security.py` 仍是**横切于 HTTP 适配层**的能力：它只依赖 `config.settings`，不认识 Agent / SQL；`app.py` 用 `Depends(...)` 把它挂到 `/ask`，而不是把校验逻辑写进路由函数。`web/chat.html` 在浏览器进程里，通过 HTTP 调 `/ask`，**不参与 Python 依赖方向**。入站边界的层次是「浏览器 → CORS 白名单 → 限流 → 认证 → 路由 → Agent」，越靠前越早挡掉无效流量；`CORSMiddleware` 在 ASGI 最外层，预检 `OPTIONS` 甚至不会走到路由依赖。

| 允许 | 禁止 |
|---|---|
| `agent.py` import `tools.py` / `llm.py` / `prompts.py` / `config.py` | `db.py` import `agent.py`（下层反向依赖上层） |
| `tools.py` import `db.py` / `config.py` | `tools.py` 直接调 LLM（越层） |
| 任意层 import `config.py` | `config.py` import 任何业务模块（会形成环） |
| 测试代码 import `src` 任意模块 | 业务代码 import `tests`（生产代码不依赖测试） |
| `api/app.py` import `agent.py` / `api/schemas.py`（与 `cli.py` 并列的第二个入口） | `api/app.py` 重写业务逻辑（只能复用 `build_agent()`） |

**为什么单向**：① 不会出现循环导入；② 第 6 步可以用 Mock 替换 `db.py`，`tools.py` 以上完全不用改；③ 换 DeepSeek 模型只动 `llm.py`，换库只动 `db.py`。

## 5. 关键设计决策与理由

| 决策 | 理由 |
|---|---|
| **用 `src/` 布局**（包放在 `src/data_qa_agent/` 而不是根目录） | Python 打包标准。避免「测试时不小心 import 到源码目录里的同名文件」，强制走安装后的包；第 3 步 `pip install -e .` 会用到它 |
| **配置层横切、全体可依赖** | 密钥、模型名、DSN 集中一处；NFR-6「密钥不散落」靠这条保证 |
| **`tests/` 镜像 `src/` 结构** | 找 `db.py` 的测试不用猜，直接去 `tests/unit/test_db.py` |
| **SQL 脚本放 `scripts/` 而非包内** | 建库是一次性运维动作，不是运行时代码；放进包里会让「装包」和「建库」混在一起 |
| **文档按步骤编号 `01_` `02_`** | 与 8 步路线一一对应，复盘时能按时间顺序读 |
| **不引入 ORM** | psycopg3 直连，你能看见每一行 SQL 是怎么发出去的；符合「一点点敲、逐行理解」 |
| **本步不创建 `api/`**（第 8 步已创建） | 服务化是第 8 步可选项，第 2 步提前建空目录只会干扰主线；2026-12-10 第 8 步收口时按真实文件补进蓝图 |
| **5.4 暂不上自定义 middleware** | 只读护栏已在 `db.validate_readonly` 落地，更靠近执行点、更可靠；`before_model` / `after_model` 属进阶主题，耗时记录随 FR-6 顺延 |
| **工具异常必须在工具边界收口** | 5.5 实测：异常冒泡会留下「有 `tool_calls`、无 `ToolMessage`」的孤儿消息污染 checkpointer，之后每轮请求都被 LLM 以 400 拒绝。翻译成 `status=error` 后状态永远完整 |

## 6. 一次问答的数据流（对照目录读一遍）

| 顺序 | 经过的文件 | 发生什么 |
|---|---|---|
| 1 | `cli.py` / `api/app.py` | 读入「2024 年各品类销售额是多少？」（两个入口任选其一） |
| 2 | `config.py` | 提供 `DEEPSEEK_*` 与 `DB_DSN` |
| 3 | `llm.py` + `prompts.py` | `get_llm()` 建模型，`SYSTEM_PROMPT`（表结构 + 七条规则）注入 `create_agent` |
| 4 | `agent.py` | 模型输出 `tool_calls`，进入工具调用四步循环 |
| 5 | `tools.py` | `query_database(sql)` 接收生成的 SELECT，转交 `run_query`；`Decimal`/`date` 归一化后返回 JSON；异常统一转成 `status=error` |
| 6 | `db.py` | `validate_readonly` 校验 → 只读角色执行 → 0 行则标 `no_data` |
| 7 | `agent.py` | `ToolMessage` 回填 rows → 模型基于 rows 生成中文结论；`no_data` / `error` 则按 FR-7 拒答 + 追问 |
| 8 | `cli.py` / `api/app.py` | 打印 / 返回答案；异常路径只报错不给结论（HTTP 层是 503 + 不回显 `str(exc)`）。结构化日志 `logging_conf.py` 暂缓 |

## 7. 需求 → 模块映射（保证没漏需求）

| 需求 | 落到哪里 |
|---|---|
| FR-1 四段链路可独立测试 | `db.py` / `tools.py` / `agent.py` 三段各自可测 |
| FR-2 只读工具（实现收敛为 1 个） | `tools.py` 的 `query_database`；表结构改由 `prompts.py` 注入 |
| FR-3 多轮会话记忆 | `agent.py` 的 `MemorySaver` + `thread_id`（5.4 已验 `history_len` 4→8→12） |
| FR-4 一键重建示例库 | `scripts/schema.sql` + `seed.sql` + `init_db.py` |
| FR-5 表结构与 PG 方言注入 | `prompts.py` 的 `DB_SCHEMA` + 规则 2 |
| FR-6 结构化日志 | `logging_conf.py`（**暂缓**，仍为可选项） |
| FR-7 诚实边界 | `db.py` 的 `no_data` 信号 + `tools.py` 透传 / `error` 兜底 + `prompts.py` 规则 3 / 7 |
| NFR-1 只读白名单 | `db.py` 的 `validate_readonly` |
| NFR-2 只读角色 | `scripts/readonly_role.sql` |
| NFR-3 Mock 测试 | `tests/conftest.py` 替换 `db.py`；第 8 步 `tests/integration/test_api.py` 用 `monkeypatch` 替换 `get_agent` |
| US-6 异常不编数值 | `tools.py` 的 `status=error` + `prompts.py` 规则 7 + `cli.py` / `api/app.py` 兜底报错 |
| US-4/US-5 换模型换库不改代码 | `config.py` + 依赖单向 |

## 8. 第 2 步验证清单（门禁）

| # | 验证项 | 命令 / 判据 |
|---|---|---|
| V-1 | 目录骨架与蓝图一致 | `find src tests -type d \| sort` 输出 5 个目录 |
| V-2 | 包可导入且版本号正确 | `PYTHONPATH=src python -c "import data_qa_agent; print(data_qa_agent.__version__)"` → `0.1.0` |
| V-3 | 无业务逻辑混入 | `src/data_qa_agent/` 下除 `__init__.py` 外暂时无 `.py` 文件 |
| V-4 | 依赖方向说得清 | 能口头回答自检问题 Q1 / Q2 |
| V-5 | 设计文档落盘 | `docs/02_architecture.md` 存在 |

**理解自检**
- Q1：为什么 `db.py` 里**不能**写 `from data_qa_agent.agent import ...`？
- Q2：为什么要多一层 `src/`，直接把 `data_qa_agent/` 放在项目根目录不行吗？

> 全绿后停下，等用户说「继续」才进入第 3 步：环境配置与依赖管理。

## 附：Win11 + PyCharm 2025.3 命令对照（2026-11-25 补充）

### 根因

PyCharm 内置终端在 Windows 上默认使用 PowerShell / cmd.exe，不认识 `mkdir -p`、`touch`、`find` 这类 Unix 命令。这不是命令写错，是 Shell 不同。

### 本机环境体检结果

| 工具 | 版本 / 路径 | 状态 |
|---|---|---|
| Git | 2.55.0，`D:\Git\cmd\git.exe` | 第 4 步可直接用 |
| Git Bash | `D:\Git\bin\bash.exe` | 存在，可用于 PyCharm Terminal |
| Python | `python` → 3.13.14；`py` → 3.12.3 | 第 3 步建议用 3.12 建 venv，生态兼容性最稳 |
| Docker | 29.9.2 | 已安装；daemon 是否运行在第 3 步验证 |
| `C:\WINDOWS\system32\bash.exe` | WSL 的 bash | **不要用作 PyCharm Shell**，文件系统是 `/mnt/c/...`，与本教程路径不一致 |

### 推荐方案：把 PyCharm Terminal 切到 Git Bash（一次配置，后面 6 步都受益）

`File → Settings → Tools → Terminal → Shell path` 填：

```
"D:\Git\bin\bash.exe"
```

- 不要填 `D:\Git\git-bash.exe`：那会弹出独立窗口，不集成在 IDE 里。
- 不要填 `C:\WINDOWS\system32\bash.exe`：那是 WSL，路径体系不同。
- 改完**关掉旧 Terminal 标签，重新开一个**才生效。
- 验证：`echo $BASH_VERSION` 有输出即成功；此后本教程所有 Bash 命令可直接照敲。

### 备选：留在 PowerShell 时的命令对照

| 教程中的 Bash 命令 | PowerShell 等价写法 |
|---|---|
| `pwd` | `Get-Location`（`pwd` 也可用） |
| `mkdir -p src/data_qa_agent tests/unit tests/integration scripts` | `New-Item -ItemType Directory -Force -Path src\data_qa_agent, tests\unit, tests\integration, scripts` |
| `find src tests -type d \| sort` | `Get-ChildItem src,tests -Recurse -Directory \| Select-Object -ExpandProperty FullName \| Sort-Object` |
| `PYTHONPATH=src python -c "..."` | `$env:PYTHONPATH="src"; python -c "..."`（PowerShell 不支持命令前缀赋值） |
| `touch tests/__init__.py tests/unit/__init__.py tests/integration/__init__.py` | `New-Item -ItemType File -Force -Path tests\__init__.py, tests\unit\__init__.py, tests\integration\__init__.py` |
| `find tests -name "__init__.py" \| sort` | `Get-ChildItem tests -Recurse -Filter __init__.py \| Select-Object -ExpandProperty FullName \| Sort-Object` |
| `... \| grep -E "pattern"` | `... \| Select-String -Pattern "pattern"`（PowerShell 没有 `grep`） |
| `cat a.txt` | `Get-Content a.txt` |

### 备选：纯图形界面（不敲任何命令）

PyCharm 左侧 Project 树 → 右键项目根 → `New → Directory`，依次建 `src` / `src/data_qa_agent` / `tests` / `tests/unit` / `tests/integration` / `scripts`；再右键各目录 → `New → Python File` 建 `__init__.py`。目录这种一次性操作用 GUI 完全不丢人，本步重点是理解分层，不是记命令。

## 附二：实现偏差与修订记录（2026-12-02，5.5 收口）

设计蓝图是「先定的边界」，实现是「后长出来的事实」。两者不一致时**改文档、并在这里留痕**，而不是让文档继续骗人。本次 v0.3 校正如下：

| 蓝图（v0.1） | 真实实现（v0.3） | 原因 |
|---|---|---|
| `agent.py` 挂 middleware 做只读护栏与耗时记录 | 5.4 **暂不上自定义 middleware**；只读护栏落在 `db.validate_readonly`，耗时记录随 FR-6 顺延 | 护栏更靠近 SQL 执行点更可靠；`before_model`/`after_model` 属进阶主题，留第 6/8 步单独讲 |
| `tools.py` 提供 3 个 `@tool`（schema / SELECT / 格式化） | 收敛为 **1 个** `query_database` | 表结构改由 `SYSTEM_PROMPT` 注入，省掉一次「先查表结构」的工具往返；结果格式化在工具内一次完成 |
| `prompts.py` 标为「编排层」 | 实为**提示层**，被 `agent.py` import | 纠正依赖方向：它不发请求、不组装 Agent |
| `logging_conf.py` 列在第 5 步 | **暂未创建** | 5.x 先跑通主链路，FR-6 顺延到第 6/8 步 |
| NFR-2 只读角色指向 `scripts/schema.sql` | 实际在 `scripts/readonly_role.sql` | 修正文件路径 |
| `cli.py` / `tests/` 全部列在第 5/6 步 | `cli.py` 已于 5.5 实现，`tests/` 第 6 步 | 进度标注；5.5 收口时补上工具异常兜底与 3 秒连接超时 |
| 目录蓝图 scripts 只有 3 个文件 | 补齐 `readonly_role.sql`、`smoke_test.py` 与 4 个 probe 脚本 | 目录随步骤生长，收口时同步 |
| 蓝图未涉及：工具异常如何收口 | 5.5 断库实测发现异常冒泡会留下**孤儿 `tool_calls`**（无配对 `ToolMessage`），污染 checkpointer，之后每轮被 LLM 以 400 拒绝 | 方案 A 修复：`tools.py` 兜成 `status=error` 保证配对；`db.py` 加 `connect_timeout=3` 让失败 3 秒内返回；`prompts.py` 规则 7 禁止编数值与虚构「连接已恢复」 |

> 第 6 步评测已按本文件模块职责表与 `01_requirements.md` 7.1 节的 E-1 ~ E-5 落地，报告见 `docs/04_evaluation.md`。（原文为当时的「待办式」表述，2026-12-04 回写为完成态。）

## 附三：交付前目录对齐（2026-12-04，v0.4）

第 2 步画的是「先定的边界」，磁盘是「后长出来的事实」。第 7 步交付前用 `git ls-files` 逐项核对，发现蓝图 v0.3 里有 5 类与事实不符的表述，全部修正并留痕：

| # | 蓝图 v0.3 | 磁盘现实 | 处理 |
|---|---|---|---|
| 1 | `docs/06_evaluation.md` / `docs/07_delivery.md` | 实际是 `docs/04_evaluation.md`，第 7 步新增 `docs/05_handover.md` | 改名；编号与 8 步路线重新对齐 |
| 2 | `docs/04_contributing.md`（标「计划中」） | 从未产出 | 从蓝图删除，移入下方「计划中」清单 |
| 3 | `tests/unit/test_agent.py` / `tests/integration/test_scenarios.py` | 实际是 `test_prompts.py`；场景测试走 `scripts/eval_agent.py`（观察式），未写成 pytest 硬断言 | 前者改名、后者删除 |
| 4 | 蓝图缺 `scripts/eval_agent.py`、`CHANGELOG.md`、`.gitattributes`、`LICENSE`、`docs/05_handover.md` | 均已产出 | 补进蓝图并标 ✅ |
| 5 | `logging_conf.py` / `api/` 画进蓝图 | 均未产出（FR-6 顺延、第 8 步可选） | 从蓝图移除，移入「计划中」清单 |

同时把各节标题的「（进行中）」回写为完成态，并把 `tests/unit/` 三份测试的实际例数（14 / 9 / 15 = 38）标进蓝图。

### 计划中（未产出，不算缺陷）

| 项 | 原计划 | 现状 |
|---|---|---|
| `src/data_qa_agent/logging_conf.py` | FR-6 结构化日志 | 未实现；模块职责表保留「暂缓」说明 |
| `tests/integration/test_scenarios.py` | D-1~D-6 场景集成测试 | 未产出；第 6 步走路线 A，用 `eval_agent.py` 真 Agent 观察代替硬断言。注意第 8 步新增的 `test_api.py` 是 HTTP 路由测试，与本行不是同一个东西 |
| `api/` | 第 8 步可选 FastAPI 服务化 | **已产出**（2026-12-10），已移入蓝图，见附四 |

> 为什么单独列「计划中」而不是删掉：蓝图若画了不存在的文件，接手者会去找、以为自己 clone 不全；但完全不提，又会让人以为这些能力被砍了。**把「故意没做」和「忘了做」分开写**，是交付文档的基本诚实。

## 附四：第 8 步服务化目录对齐（2026-12-10，v0.5）

第 8 步收口时第二次用 `git ls-files` + 磁盘核对，把「当时正确、现在过期」的表述同步过来：

| # | v0.4 表述 | 第 8 步后的现实 | 处理 |
|---|---|---|---|
| 1 | 蓝图 `└── api/  # 第 8 步（可选）服务化时再建` | `api/` 已产出 `__init__.py` / `schemas.py` / `app.py` 三个文件 | 换成真实目录树，标注出生步骤 |
| 2 | `tests/integration/` 只有 `__init__.py` | 新增 `test_api.py`（5 例离线集成测试） | 补进蓝图；`test_scenarios.py` 仍未产出，保留在「计划中」 |
| 3 | 模块职责表与依赖方向只有 `cli.py` 一个入口 | 新增 `api/app.py` 并列入口，复用同一 `build_agent()` | 职责表加两行；依赖方向补充说明（业务逻辑一行未改） |
| 4 | 第 5 节决策「本步不创建 `api/`」 | 第 2 步不建是对的，第 8 步建了 | **历史决策不改写**，只在该行补注结果 |
| 5 | V-2 验收判据写 `→ 0.1.0` | 当前版本 `0.2.0` | **历史验收记录不改写**，在此加注：那是第 2 步当时的实测值，当前值见 `pyproject.toml` / `__init__.py` / `api/app.py` 三处同步 |
| 6 | 「计划中」清单 `api/` 标「未建」 | 已产出 | 改为已产出并指向本附 |
| 7 | 数据流表第 1 / 8 步只写 `cli.py` | 两个入口 | 就地补上 `api/app.py`，并注明 HTTP 异常路径是 503 |

> 为什么 4、5 不直接改掉：`0.1.0` 与「本步不创建」是**当时的事实**，改写历史等于伪造过程。做法仍是「历史不改写、状态就地更新、差异在这里留痕」——与第 7 步附三同一套规矩。

## 附五：第 9 步前端 / 安全加固目录对齐（2026-12-10，v0.6）

第 9 步收口时第三次用 `git ls-files` + 磁盘核对，把「当时正确、现在过期」的表述同步过来：

| # | v0.5 表述 | 第 9 步后的现实 | 处理 |
|---|---|---|---|
| 1 | 蓝图 `api/` 只有三个文件 | 新增 `api/security.py`，新增顶层 `web/chat.html` | 补进目录树并标注出生步骤 |
| 2 | `tests/unit/` 只有三个测试文件、`test_api.py` 5 例 | 新增 `test_security.py`（11 例）；`test_api.py` 扩至 14 例 | 补进蓝图并改例数 |
| 3 | 模块职责表没有安全边界与浏览器客户端 | 两者都是真实模块 | 加两行，并更新 `config.py` / `api/app.py` 的职责描述 |
| 4 | 依赖方向只说明 `api/app.py` 是并列入口 | 新增 `api/security.py` 横切依赖与浏览器客户端 | 在第 4 节补一段说明入站层次 |
| 5 | 附四 V-2 加注写「当前版本 `0.2.0`」 | 当前版本 `0.3.0` | **历史加注不改写**，只在此说明：三处版本号已同步 `0.3.0` |
| 6 | 需求文档 Out of scope 写「前端界面」 | 第 9 步补了静态聊天页 | 在 `01_requirements.md` 就地注明并在修订记录 v0.9 留痕 |
| 7 | 表头 v0.5 / 上游 v0.8 / 状态第 1–8 步 | 蓝图与状态都随第 9 步变化 | 表头就地更新为 v0.6 / v0.9 / 第 1–8 步 + 第 9 步 |

> 仍是「历史不改写、状态就地更新、差异在这里留痕」：附四的 `0.2.0` 加注、第 2 步 V-2 的 `0.1.0`、第 5 节决策「本步不创建 `api/`」全部保留原文；只把目录树、模块职责表、例数与表头这些**状态类**内容同步到磁盘现实。

> 三层入站边界与两层只读护栏方向相反，改代码时别混为一谈；完整边界图见 `docs/05_handover.md` 第 3 节与附五。
