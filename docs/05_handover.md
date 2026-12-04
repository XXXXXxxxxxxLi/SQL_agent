# 交接手册 · data-qa-agent

| 项目 | 内容 |
|---|---|
| 版本 | v1.0 |
| 日期 | 2026-12-04 |
| 读者 | **第一次接手并要维护本仓库的人** |
| 上游 | `README.md`（怎么跑）、`docs/01~04`（怎么来的） |
| 状态 | 第 1–7 步已交付；第 8 步服务化未实现 |

## 0. 这份文档和 README 的分工

| | README | 本手册 |
|---|---|---|
| 回答 | 怎么在 5 分钟内跑起来 | 接手后不踩坑、知道边界、知道改一处要连带改哪些 |
| 假设读者 | 从没见过项目的人 | 已经能跑起来、准备改代码的人 |
| 会不会重复 | 会重复少量命令 | **不复述**命令，只写 README 没写的东西 |

> 真实交付里这两份必须分开：README 塞满维护细节，第一次跑的人读不完；交接手册复述 README，接手的人等于没拿到东西。

## 1. 先确认你真的接上了（验收清单）

三条命令，按顺序：

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/ -q
docker compose up -d --wait
.\.venv\Scripts\python.exe scripts/eval_agent.py
```

- `pytest` 全绿只证明**离线逻辑**没坏，不证明环境接上了（它连的是 Mock 数据库、不花 API）。
- 真正的接手验证是**跑一次 CLI 问 D-1**：`2024 年各品类的销售额是多少？` → 应返回 `3019.00 / 581.00 / 204.00`。
- 评测脚本会**覆盖** `docs/04_evaluation.md`，重跑后 E-3 的人工复核备注需要重新补记（见第 5 节）。

## 2. 系统边界：什么在仓库里、什么不在

接手者最常问的「我的数据呢 / 怎么跑不起来」，答案基本都在这张表里：

| 不在仓库 | 为什么 | 从哪拿 |
|---|---|---|
| `.env` | 密钥隔离，`.gitignore` 排除 | 从 `.env.example` 复制，自己填 `DEEPSEEK_API_KEY` |
| Docker 卷 `pgdata`（表和数据） | 数据库运行时状态，不进版本库 | `scripts/init_db.py` 一键重建（幂等） |
| `.venv` | 每台机器重建 | `python -m venv .venv` 后 `pip install -e ".[dev]"` |
| DeepSeek Key 与额度 | 账号资产，不是代码 | 自己的开放平台账号 |
| `MemorySaver` 里的会话历史 | **纯内存** | 进程退出即清空，无持久化；换持久化要接别的 checkpointer |
| GitHub remote / 代理配置 | 本机网络环境 | 本机 `git config`，每台机器各自设置 |

## 3. 两条只读护栏在哪，改的时候别拆错

LLM 生成的 SQL 属**不可信输入**，护栏是两层独立的，任一层失效另一层仍挡得住：

| 层 | 位置 | 做了什么 |
|---|---|---|
| 应用层 | `db.validate_readonly`（`src/data_qa_agent/db.py`） | 正则白名单：只放行 `SELECT` / `WITH`，拦截写关键字、多语句、注释；`MAX_ROWS=50` 截断 |
| 数据库层 | `scripts/readonly_role.sql` 的 `agent_readonly` | `CONNECT` → `USAGE ON SCHEMA` → `SELECT ON ALL TABLES` → `ALTER DEFAULT PRIVILEGES` 四段授权链 |

改动时的三个坑：

1. 改白名单必须同步 `tests/unit/test_db.py` 的**参数化拒绝用例**，否则测试会假绿；
2. `GRANT SELECT ON ALL TABLES` 是**一次性快照**，只对当时已存在的表生效；重建库后新表靠 `ALTER DEFAULT PRIVILEGES` 自动授权，`init_db.py` 才有资格不重新 GRANT；
3. 白名单是**正则不是 SQL 解析器**，复杂绕过需人工审计，别把它当成形式化安全证明。

## 4. 改一处，要连带改哪些（同步清单）

这是本手册最值钱的一张表 —— 项目里的隐性耦合都在这里：

| 你改了 | 必须同步 |
|---|---|
| `scripts/schema.sql` 的字段 / 表名 | `prompts.py` 的 `DB_SCHEMA`、`seed.sql`、评测黄金答案、`docs/04_evaluation.md` |
| `prompts.py` 的规则编号或文字 | `tests/unit/test_prompts.py` 的七条锚点断言（它们锁死的是规则文本） |
| `db.py` 的只读白名单 | `tests/unit/test_db.py` 的放行 / 拒绝参数化用例 |
| `tools.py` 的 `ok / no_data / rejected / error` 四态契约 | `prompts.py` 规则 3 / 4 / 7、`tests/unit/test_tools.py` 四态断言 |
| 评测题目或黄金答案 | `scripts/eval_agent.py`，然后重跑生成 `docs/04_evaluation.md` |
| 新增 / 改名 / 删除文件 | `docs/02_architecture.md` 目录蓝图、`README.md` 目录表 |
| 任何**能力净变化** | `CHANGELOG.md`（按策展标准，**不要**抄 `git log`） |

> 为什么靠人记：项目小，没有 CI 做文档一致性检查；把「改 A 必须改 B」写下来，比指望后来者自己发现便宜得多。

## 5. 已知边界与未实现项（别误以为是坏了）

| 项 | 现状 | 影响 |
|---|---|---|
| `logging_conf.py` / FR-6 结构化日志 | **未实现** | 无耗时记录与结构化日志，排查靠 CLI 报错 |
| `api/` FastAPI 服务化 | 第 8 步可选，**未实现** | 只有命令行入口 |
| `tests/integration/` | 只有 `__init__.py` | 场景验证走 `eval_agent.py` 的**观察式**评测，不是 pytest 硬断言 |
| `MemorySaver` | 纯内存 | 重启丢会话；`thread_id` 只是本进程内的钥匙 |
| 模型答案有波动 | 评测用 `OBSERVE` 而非硬断言 | E-3 现场证据：`1709/2095` 标准四舍五入 `81.58%`，模型答 `81.59%`。**小数末位不要硬断言** |
| `docs/04_evaluation.md` 的 E-3 人工备注 | 会被重跑覆盖 | 每次跑完 `eval_agent.py` 需重新补记 |
| 只读白名单 | 正则，非 SQL 解析器 | 见第 3 节 |
| Windows PowerShell 5.1 | 读 UTF-8 无 BOM 中文需 `-Encoding UTF8` | 是控制台显示问题，**文件没坏、不要加 BOM** |

## 6. 出问题先查这几处（故障定位表）

| 症状 | 先查 |
|---|---|
| `OpenAIInvalidRequestError` / 400，且之后每轮都失败 | **孤儿 `tool_calls` 污染 checkpointer**：确认 `tools.py` 的 `except Exception` → `status=error` 分支还在；重启进程清空会话 |
| 断库后等几十秒才报错 | `db.py` 的 `connect_timeout=3` 是否被改掉；Docker Desktop 是否运行 |
| `ValidationError: Field required` | `.env` 是否被从 `scripts/` 之类的目录读到；`config.py` 用 `__file__` 绝对路径定位 |
| `LF will be replaced by CRLF` warning | `core.autocrlf=true` + `.gitattributes`；仓库内一律 LF，warning 无害 |
| 中文乱码 | `Get-Content -Encoding UTF8 <文件>`；见第 5 节 |
| `git push` 失败 443 / timeout | 本机代理 `http.https://github.com.proxy` 与 VPN 状态 |
| 评测数字对不上 | 先跑 `init_db.py` 重建（确认 `orders=16`），再看 `docs/04_evaluation.md` 黄金基线 |

## 7. 版本与变更记录怎么读

- `CHANGELOG.md` 是**策展**不是流水账：判断标准「接手者看到这条会不会做出不同决定」。merge / typo / 本地手敲事故不写；`git log` 负责记过程。
- `docs/01_requirements.md` 修订记录、`docs/02_architecture.md` 附二 / 附三负责**留痕**：哪条设计被改过、为什么改，都在这两处，不要回头去改历史正文。
- 文档编号 `01~05` 对应第 1、2、3、6、7 步，不是连续步骤号；`04` 是评测报告、`05` 是交接手册。

## 8. 接手后建议做的第一件事

跑一遍 `pytest` + `eval_agent.py`，把输出与 `docs/04_evaluation.md` 对一遍，确认黄金基线没漂（D-1 = `3019.00 / 581.00 / 204.00`，`orders = 16`）。**基线对了，后面的改动才有参照物** —— 这也是第 6 步坚持留下可复跑评测脚本的原因。
