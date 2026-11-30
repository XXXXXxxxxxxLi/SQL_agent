# 项目结构设计与脚手架 · 第 2 步

| 项目 | 内容 |
|---|---|
| 版本 | v0.1 |
| 日期 | 2026-11-25 |
| 状态 | 蓝图已定，骨架待搭建 |
| 上游 | `docs/01_requirements.md` v0.3 |

## 1. 本步目标

把需求文档中的「运行时五层结构」翻译成「磁盘上的目录结构」，建立**空骨架**。本步不写任何业务逻辑代码，只回答一个问题：**哪一类代码应该放在哪个文件里，以及为什么。**

> 真实公司里这一步叫「技术方案设计 / 脚手架评审」。先定边界再写代码，是为了让后面 5、6 步的模块能独立开发、独立测试、独立替换。

## 2. 目录蓝图（标注每个文件的出生步骤）

```
项目根目录/
├── docker-compose.yml          # 第 3 步  PG 16 容器定义
├── pyproject.toml              # 第 3 步  依赖与项目元数据（src 布局在此声明）
├── .env.example                # 第 3 步  配置键名模板，无真实值
├── .env                        # 第 3 步  本地真实配置（.gitignore 排除）
├── .gitignore                  # 第 4 步
├── README.md                   # 第 4 步建骨架，第 7 步补全
├── CHANGELOG.md                # 第 7 步
├── docs/
│   ├── 01_requirements.md      # ✅ 第 1 步已完成
│   ├── 02_architecture.md      # ✅ 本步产出
│   ├── 03_setup.md             # 第 3 步  环境搭建记录
│   ├── 04_contributing.md      # 第 4 步  提交与分支规范
│   ├── 06_evaluation.md        # 第 6 步  评测报告
│   └── 07_delivery.md          # 第 7 步  复盘
├── scripts/
│   ├── schema.sql              # 第 3 步  建表 DDL
│   ├── seed.sql                # 第 3 步  测试数据
│   └── init_db.py              # 第 3 步  一条命令重建示例库
├── src/
│   └── data_qa_agent/
│       ├── __init__.py         # ✅ 第 2 步  包标记 + 版本号
│       ├── config.py           # 第 3 步  pydantic-settings 配置层
│       ├── logging_conf.py     # 第 5 步  结构化日志（横切）
│       ├── db.py               # 第 5 步  数据访问层：连接 + 只读执行 + SQL 校验
│       ├── tools.py            # 第 5 步  能力层：3 个 @tool
│       ├── prompts.py          # 第 5 步  编排层：Prompt 模板（含 PG 方言声明）
│       ├── llm.py              # 第 5 步  模型层：ChatOpenAI 工厂
│       ├── agent.py            # 第 5 步  编排层：工具调用循环
│       └── cli.py              # 第 5 步  交互层：命令行入口
├── tests/
│   ├── __init__.py             # ✅ 第 2 步
│   ├── conftest.py             # 第 6 步  Mock LLM / Mock DB fixture
│   ├── unit/
│   │   ├── __init__.py         # ✅ 第 2 步
│   │   ├── test_db.py          # 第 6 步
│   │   ├── test_tools.py       # 第 6 步
│   │   └── test_agent.py       # 第 6 步
│   └── integration/
│       ├── __init__.py         # ✅ 第 2 步
│       └── test_scenarios.py   # 第 6 步  D-1 ~ D-5 场景
└── api/                        # 第 8 步（可选）FastAPI 服务化时再建
```

> 目录是「长出来」的，不是一次建齐的。第 2 步只创建 `✅` 标记的目录与文件，其余在第 3–8 步按需添加。

## 3. 模块职责表（一个模块一件事）

| 文件 | 层 | 唯一职责 | 明确不负责 |
|---|---|---|---|
| `config.py` | 横切 | 读取并校验 `.env`，对外只暴露一个 `settings` 对象 | 不连数据库、不调模型 |
| `db.py` | 数据层 | 建连接、校验 SQL 只读、执行并返回行 | 不认识「Agent」「工具」「提示词」 |
| `tools.py` | 能力层 | 把 `db.py` 的能力包装成 LangChain 的 `@tool` | 不写 SQL 生成逻辑、不调 LLM |
| `prompts.py` | 编排层 | 存放提示词模板与 PG 方言约束 | 不发请求 |
| `llm.py` | 模型层 | 创建并返回 `ChatOpenAI` 实例 | 不含业务提示词 |
| `agent.py` | 编排层 | 用 `create_agent` 组装「提问 → 工具循环 → 结论」，挂 middleware 做只读护栏与耗时记录 | 不直接写连接字符串 |
| `cli.py` | 交互层 | 读用户输入、打印结果 | 不含任何业务逻辑 |
| `logging_conf.py` | 横切 | 统一日志格式与耗时记录 | 不改业务结果 |

## 4. 依赖方向（硬规则）

**箭头 = 谁 import 谁，只能从上往下，禁止反向。**

```
cli.py  →  agent.py  →  tools.py  →  db.py  →  PostgreSQL 16
              ↓            ↓            ↓
          llm.py       prompts.py   （无更下层依赖）
              ↓            ↓
          config.py ←── 所有层都可以 import（横切）
```

| 允许 | 禁止 |
|---|---|
| `agent.py` import `tools.py` / `llm.py` / `prompts.py` / `config.py` | `db.py` import `agent.py`（下层反向依赖上层） |
| `tools.py` import `db.py` / `config.py` | `tools.py` 直接调 LLM（越层） |
| 任意层 import `config.py` | `config.py` import 任何业务模块（会形成环） |
| 测试代码 import `src` 任意模块 | 业务代码 import `tests`（生产代码不依赖测试） |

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
| **本步不创建 `api/`** | 服务化是第 8 步可选项，提前建空目录只会干扰主线 |

## 6. 一次问答的数据流（对照目录读一遍）

| 顺序 | 经过的文件 | 发生什么 |
|---|---|---|
| 1 | `cli.py` | 读入「2024 年各品类销售额是多少？」 |
| 2 | `config.py` | 提供 `DEEPSEEK_*` 与 `DB_DSN` |
| 3 | `llm.py` + `prompts.py` | 建模型实例，拼出「PG 16 方言 + 表结构」的提示词 |
| 4 | `agent.py` | 模型决定调用工具，进入工具循环 |
| 5 | `tools.py` | 先查表结构，再提交生成的 SELECT |
| 6 | `db.py` | 校验只读 → 用只读角色执行 → 返回行 |
| 7 | `agent.py` | 把行结果交回模型，生成中文结论 |
| 8 | `cli.py` + `logging_conf.py` | 打印答案，记录 SQL / 耗时 / token |

## 7. 需求 → 模块映射（保证没漏需求）

| 需求 | 落到哪里 |
|---|---|
| FR-1 四段链路可独立测试 | `db.py` / `tools.py` / `agent.py` 三段各自可测 |
| FR-2 三个只读工具 | `tools.py` |
| FR-4 一键重建示例库 | `scripts/schema.sql` + `seed.sql` + `init_db.py` |
| FR-5 PG 方言声明 | `prompts.py` |
| FR-6 结构化日志 | `logging_conf.py` |
| NFR-1 只读白名单 | `db.py` |
| NFR-2 只读角色 | `scripts/schema.sql` 的 GRANT 语句 |
| NFR-3 Mock 测试 | `tests/conftest.py` 替换 `db.py` |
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
