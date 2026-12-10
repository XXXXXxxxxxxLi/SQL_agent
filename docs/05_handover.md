# 交接手册 · data-qa-agent

| 项目 | 内容 |
|---|---|
| 版本 | v1.2（2026-12-10 第 9 步前端 / 安全加固同步） |
| 日期 | 2026-12-04 初稿 / 2026-12-10 两次同步 |
| 读者 | **第一次接手并要维护本仓库的人** |
| 上游 | `README.md`（怎么跑）、`docs/01~04`（怎么来的） |
| 状态 | 第 1–8 步与第 9 步已交付；两个入口 + 一个浏览器客户端并存 |

## 0. 这份文档和 README 的分工

| | README | 本手册 |
|---|---|---|
| 回答 | 怎么在 5 分钟内跑起来 | 接手后不踩坑、知道边界、知道改一处要连带改哪些 |
| 假设读者 | 从没见过项目的人 | 已经能跑起来、准备改代码的人 |
| 会不会重复 | 会重复少量命令 | **不复述**命令，只写 README 没写的东西 |

> 真实交付里这两份必须分开：README 塞满维护细节，第一次跑的人读不完；交接手册复述 README，接手的人等于没拿到东西。

## 1. 先确认你真的接上了（验收清单）

按顺序（HTTP 服务与静态页各另开一个终端）：

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -q          # 63 例：unit 49 + integration 14
docker compose up -d --wait
.\.venv\Scripts\python.exe -m uvicorn api.app:app --host 127.0.0.1 --port 8000   # 终端 A
.\.venv\Scripts\python.exe -m http.server 5500 --directory web                   # 终端 B
.\.venv\Scripts\python.exe scripts/eval_agent.py
```

- `pytest` 全绿只证明**离线逻辑**没坏，不证明环境接上了（单测连 Mock 数据库、集成测试 Mock 掉 `get_agent`，都不花 API）。
- 真正的接手验证是**跑一次 CLI 问 D-1**：`2024 年各品类的销售额是多少？` → 应返回 `3019.00 / 581.00 / 204.00`。
- HTTP 入口单独验一次：`GET /health` 返回 `{"status":"ok"}`（零外部依赖、无需密钥），`POST /ask` **带 `X-API-Key`** 能返回答案且响应里的 `thread_id` 可用于第二轮续问。
- 浏览器入口验一次：打开 `http://127.0.0.1:5500/chat.html`，右上角填 `.env` 里的 `API_ACCESS_KEY`，问 D-1 应得到同样三个数字。
- 评测脚本会**覆盖** `docs/04_evaluation.md`，重跑后 E-3 的人工复核备注需要重新补记（见第 5 节）。

## 2. 系统边界：什么在仓库里、什么不在

接手者最常问的「我的数据呢 / 怎么跑不起来」，答案基本都在这张表里：

| 不在仓库 | 为什么 | 从哪拿 |
|---|---|---|
| `.env` | 密钥隔离，`.gitignore` 排除 | 从 `.env.example` 复制，自己填 `DEEPSEEK_API_KEY` **与 `API_ACCESS_KEY`** |
| Docker 卷 `pgdata`（表和数据） | 数据库运行时状态，不进版本库 | `scripts/init_db.py` 一键重建（幂等） |
| `.venv` | 每台机器重建 | `python -m venv .venv` 后 `pip install -e ".[dev]"` |
| DeepSeek Key 与额度 | 账号资产，不是代码 | 自己的开放平台账号 |
| 静态页的访问密钥 | **不写进 `web/chat.html`**（静态文件可提交） | 用户在页面右上角输入，只存浏览器 `sessionStorage` |
| `MemorySaver` 里的会话历史 | **纯内存** | 进程退出即清空，无持久化；换持久化要接别的 checkpointer |
| 限流计数 | 进程内 `deque`，uvicorn 重启即清零 | 生产要换 Redis / 网关层 |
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

> 另外三道是**出站方向**的纵深防御，别和上面两层混为一谈：工具边界的 `status=error` → API 边界的 503（只放异常类型名、不回显 `str(exc)`）→ `response_model` 响应过滤。三道各管一段，不重叠。

> 第 9 步又加了**入站方向**三道，方向与上面完全相反，别混：CORS 明确 origin 白名单（挡陌生网页）→ 单 IP 滑动窗口限流（挡滥用 / 试探）→ `X-API-Key` 认证（挡无凭证调用）。顺序刻意是「先限流后认证」，否则无效 Key 可以无限次试探而不消耗配额。`/health` 三道都不挂，保持探活零门槛。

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
| 版本号 | `pyproject.toml`、`src/data_qa_agent/__init__.py`、`api/app.py` 的 `version=` **三处同步** |
| HTTP 路由 / 请求响应契约 | `api/schemas.py`、`tests/integration/test_api.py` 的断言、`README.md` 启动方式 |
| 新入口（如 `api/` / `web/`）的状态 | `README.md` 状态块、本手册第 1 节验收清单与**第 5 节已知边界表**（边界表最容易漏，见附四 / 附五） |
| `api/security.py` 的认证 / 限流逻辑 | `tests/unit/test_security.py`、`tests/integration/test_api.py` 的 401 / 429 断言、`README.md` 安全约定 |
| `.env` 的 `ALLOWED_ORIGINS` | 静态页实际打开地址（origin 必须**精确匹配**）、`tests/integration/test_api.py` 的 `ORIGIN`（它从配置读，会跟着走） |
| `web/chat.html` 的 `API_BASE` / 请求头 | uvicorn 端口、`.env` 的 `API_ACCESS_KEY`、后端 `allow_headers` 是否放行该自定义头 |

> 为什么靠人记：项目小，没有 CI 做文档一致性检查；把「改 A 必须改 B」写下来，比指望后来者自己发现便宜得多。

## 5. 已知边界与未实现项（别误以为是坏了）

| 项 | 现状 | 影响 |
|---|---|---|
| `logging_conf.py` / FR-6 结构化日志 | **未实现** | 无耗时记录与结构化日志，排查靠 CLI / HTTP 报错 |
| `api/` FastAPI 服务化 | **已实现**（第 8 步）：`GET /health` / `POST /ask` | 两个入口并存，业务逻辑共用 `build_agent()` |
| 第 9 步 HTTP 边界 | **已实现**：明确 origin 白名单 + `X-API-Key` 认证 + 进程内限流 | **不含**异步化、Docker 化部署、SSE、持久化 checkpointer、Redis / 网关级限流、HTTPS、用户登录体系 |
| `web/chat.html` | **已实现**：原生静态页 | 无框架 / 构建 / 打包；不能用 `file://` 双击打开（origin=`null` 不在白名单），必须走 `http.server 5500` |
| 限流 | 进程内 `deque` 滑动窗口，默认 10 次 / 分钟 / IP | 多 worker 各自计数、重启清零；只防单机滥用，不是分布式限流 |
| `tests/integration/` | 已有 `test_api.py`（14 例 HTTP 路由离线测试） | **场景**验证仍走 `eval_agent.py` 的**观察式**评测，不是 pytest 硬断言；两者测的不是一回事 |
| `MemorySaver` | 纯内存 | 重启丢会话；`thread_id` 只是本进程内的钥匙，HTTP 层由 `uuid4()` 生成并回传 |
| 模型答案有波动 | 评测用 `OBSERVE` 而非硬断言 | E-3 现场证据：`1709/2095` 标准四舍五入 `81.58%`，模型答 `81.59%`。**小数末位不要硬断言** |
| `docs/04_evaluation.md` 的 E-3 人工备注 | 会被重跑覆盖 | 每次跑完 `eval_agent.py` 需重新补记 |
| 只读白名单 | 正则，非 SQL 解析器 | 见第 3 节 |
| Windows PowerShell 5.1 | 读 UTF-8 无 BOM 中文需 `-Encoding UTF8` | 是控制台显示问题，**文件没坏、不要加 BOM** |
| `.env.example` 与本机 `.env` 的两处配置值 | 模板保留 `deepseek-chat` + `/v1`；本机实测用 `deepseek-flash` + 不带 `/v1` | 用户 2026-12-10 拍板模板**保持原样**。复制模板后请按开放平台当前可用值改 `.env`，两者差异不是故障，详见附四 |

## 6. 出问题先查这几处（故障定位表）

| 症状 | 先查 |
|---|---|
| `OpenAIInvalidRequestError` / 400，且之后每轮都失败 | **孤儿 `tool_calls` 污染 checkpointer**：确认 `tools.py` 的 `except Exception` → `status=error` 分支还在；重启进程清空会话 |
| 断库后等几十秒才报错 | `db.py` 的 `connect_timeout=3` 是否被改掉；Docker Desktop 是否运行 |
| `POST /ask` 返回 503 | 看 `detail` 里的**异常类型名**（不是消息文本）定位是 LLM / 网络 / DB 哪一段挂了；`status=error` 已在工具边界兜住 DB 异常，503 兜的是模型调用本身失败 |
| `POST /ask` 第二轮答非所问 | `thread_id` 有没有原样回传：`api/app.py` 里传给 Agent 的 `config["configurable"]["thread_id"]` 必须等于响应里的 `thread_id`（`tests/integration/test_api.py` 有断言守着） |
| `POST /ask` 返回 422 | 请求体缺 `question` 或为空串；校验由 `api/schemas.py` 的 `Field(..., min_length=1)` 自动完成，路由里没有手写校验 |
| `POST /ask` 返回 401 | 三选一：没带 `X-API-Key`、Key 与 `.env` 的 `API_ACCESS_KEY` 不一致、服务端根本没配这个键（fail-secure）。`/health` 仍 200 说明服务活着 |
| `POST /ask` 返回 429 | 单 IP 超 `RATE_LIMIT_PER_MINUTE`；看 `Retry-After` 秒数，滑动窗口会自动恢复，或重启 uvicorn 清零 |
| 浏览器提示 CORS / 预检失败 | 页面是不是用 `http://127.0.0.1:5500` 或 `http://localhost:5500` 打开的（`file://` 的 origin 是 `null`）；`ALLOWED_ORIGINS` 有没有包含它；`allow_headers` 有没有放行 `X-API-Key` |
| 聊天页「无法连接后端」 | uvicorn 8000 是否在跑、改完代码有没有**重启**进程（Python 不会热加载）、`API_BASE` 端口是否写对 |
| 聊天页一直 401 | 右上角密钥与 `.env` 的 `API_ACCESS_KEY` 是否一致；密钥只存 `sessionStorage`，换个标签页要重填 |
| `ValidationError: Field required` | `.env` 是否被从 `scripts/` 之类的目录读到；`config.py` 用 `__file__` 绝对路径定位 |
| `LF will be replaced by CRLF` warning | `core.autocrlf=true` + `.gitattributes`；仓库内一律 LF，warning 无害 |
| 中文乱码 | `Get-Content -Encoding UTF8 <文件>`；见第 5 节 |
| `git push` 失败 443 / timeout | 本机代理 `http.https://github.com.proxy` 与 VPN 状态 |
| 评测数字对不上 | 先跑 `init_db.py` 重建（确认 `orders=16`），再看 `docs/04_evaluation.md` 黄金基线 |

## 7. 版本与变更记录怎么读

- `CHANGELOG.md` 是**策展**不是流水账：判断标准「接手者看到这条会不会做出不同决定」。merge / typo / 本地手敲事故不写；`git log` 负责记过程。
- 当前 `CHANGELOG.md` 有 `[0.1.0]` / `[0.2.0]` / `[0.3.0]` 三段：CLI 闭环 → HTTP 服务化 → 浏览器聊天窗口 + 安全加固。后两段都是**新增**段而不是改写旧段 —— 历史版本段永不改写。
- `docs/01_requirements.md` 修订记录、`docs/02_architecture.md` 附二 / 附三 / 附四 / 附五负责**留痕**：哪条设计被改过、为什么改，都在这几处，不要回头去改历史正文。
- 文档编号 `01~05` 对应第 1、2、3、6、7 步，不是连续步骤号；`04` 是评测报告、`05` 是交接手册。

## 8. 接手后建议做的第一件事

跑一遍 `pytest` + `eval_agent.py`，把输出与 `docs/04_evaluation.md` 对一遍，确认黄金基线没漂（D-1 = `3019.00 / 581.00 / 204.00`，`orders = 16`）。**基线对了，后面的改动才有参照物** —— 这也是第 6 步坚持留下可复跑评测脚本的原因。

## 附四：第 8 步文档同步留痕（2026-12-10，v1.1）

第 8 步代码收口后，按第 4 节同步清单实地跑了一遍，改了这些：

| # | 过期表述 | 处理 | 为什么这条要改 |
|---|---|---|---|
| 1 | 状态行「第 1–7 步 / 第 8 步未实现」 | README、需求、架构、本手册头部就地更新为第 1–8 步 | 状态表述，不是历史 |
| 2 | 第 5 节「`api/` 未实现 / 只有命令行入口」 | 改为已实现并列出两个端点 | **最危险**：会让接手者以为没有 HTTP 入口，从而做出错误决定 |
| 3 | 第 5 节「`tests/integration/` 只有 `__init__.py`」 | 改为已有 `test_api.py` 5 例，并说明与观察式评测不是一回事 | 同上 |
| 4 | 第 1 节验收清单只跑 `tests/unit/` | 改为 `tests/` 全套 + 补一条 uvicorn 起服务冒烟 | 接手验收要覆盖新增入口 |
| 5 | 架构蓝图 `api/` 标「可选、服务化时再建」 | 换真实目录树，见 `02_architecture.md` 附四 | 蓝图只画真实存在的文件 |
| 6 | 需求 / 环境文档 `deepseek-chat`、强制 `/v1` | 对齐本机 `.env` 实测值 `deepseek-flash` / 不带 `/v1` | 配置类事实，以实测为准 |
| 7 | `pyproject.toml` / `__init__.py` / `api/app.py` 的 `0.1.0` | 三处同步 `0.2.0` | 加能力 → SemVer MINOR 进位 |
| 8 | `CHANGELOG.md` 只有 `0.1.0` 段 | **新增** `[0.2.0]` 段 | 能力净变化要策展记录，旧段不改写 |
| 9 | 第 4 节同步清单本身 | 补「版本号三处」「HTTP 契约」「新入口状态」三行 | 清单要跟着系统一起长 |
| 10 | 第 6 节故障定位表 | 补 503 / 多轮答非所问 / 422 三条 | 新入口要有对应的排查路径 |

> **三类分流是这次同步的核心**：历史记录（`CHANGELOG` 的 `0.1.0` 段、架构第 2 步 V-2 验收值）**不改写**；状态表述（第 1–7 步、未实现、目录占位）**就地更新**；刻意保留的差异（`.env.example` 模板）**在这里注明**。全局替换会把前两类一起改坏。

> **已知差异（用户 2026-12-10 拍板保留）**：`.env.example` 仍是 `DEEPSEEK_MODEL=deepseek-chat` 与 `DEEPSEEK_BASE_URL=https://api.deepseek.com/v1`；本机 `.env` 实测用 `deepseek-flash` 与 `https://api.deepseek.com`（不带 `/v1`），5.0 冒烟已验证可用。模板只负责给出键名和占位值，**复制后必须按开放平台当前可用值修改 `.env`**；这不是故障，也没有为了对齐去改用户已拍板的模板。

## 附五：第 9 步文档同步留痕（2026-12-10，v1.2）

第 9 步代码收口后，再次按第 4 节同步清单实地跑了一遍：

| # | 过期表述 | 处理 | 为什么这条要改 |
|---|---|---|---|
| 1 | 状态行「第 1–8 步」 | README、需求、架构、本手册头部就地更新为「第 1–8 步 + 第 9 步」 | 状态表述，不是历史 |
| 2 | 第 5 节「HTTP 层**不含**认证、限流」 | 拆成两行：服务化已实现 / 第 9 步边界已实现，并另列剩余未做项 | **最危险**：会让接手者以为服务仍在裸奔，从而漏配 `API_ACCESS_KEY` |
| 3 | 第 1 节验收清单 43 例、无静态页 | 改 63 例 + 补 `http.server 5500` 与浏览器验证 | 接手验收要覆盖新增入口 |
| 4 | 第 2 节系统边界表 | 补「静态页访问密钥」「限流计数」两行 | 新资产要说清「不在仓库、从哪拿」 |
| 5 | 第 3 节只有出站三道 | 补入站三道，并强调方向相反、顺序理由 | 边界图不全会导致误拆 |
| 6 | 第 4 节同步清单 | 补 `api/security.py`、`ALLOWED_ORIGINS`、`web/chat.html` 三行 | 清单要跟着系统一起长 |
| 7 | 第 6 节故障定位表 | 补 401 / 429 / CORS 预检 / 页面连不上 / 页面 401 五条 | 新入口要有对应的排查路径 |
| 8 | 三处版本号 `0.2.0` + CHANGELOG 两段 | 三处同步 `0.3.0`、CHANGELOG **新增** `[0.3.0]` | 加能力 → SemVer MINOR 进位，旧段不改写 |
| 9 | 需求文档 Out of scope 写「前端界面」 | 就地注明第 9 步补了静态页，并在修订记录 v0.9 留痕 | 需求边界必须与现实一致，否则接手者会以为前端被砍了 |
| 10 | 架构蓝图 / 模块职责表 | 补 `api/security.py`、`web/`、`tests/unit/test_security.py`，见 `02_architecture.md` 附五 | 蓝图只画真实存在的文件 |

> 仍是同一套「三类分流」：历史记录（附四、`CHANGELOG` 旧段、架构 V-2 验收值）**不改写**；状态表述（第 1–8 步、未实现、例数）**就地更新**；刻意保留的差异（`.env.example` 模板）**在附四注明**。

> **配置模板的边界**：`.env.example` 里 9.3 新增的三行是**新键**，不属于用户拍板保留的旧两行差异；本地 `.env` 已追加可用的开发值（`API_ACCESS_KEY` 为本地 demo 值，换成自己的随机值即可），`.env` 仍被 `.gitignore` 排除、不入库。
