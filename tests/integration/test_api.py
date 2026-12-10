"""API 集成测试：用 TestClient 在进程内打 HTTP 路由，全程离线。

设计思路（9.3 更新）：
1. 不真连库、不真调 LLM —— monkeypatch 把 get_agent 换成假 Agent。
2. 加了认证 / 限流后，autouse fixture 统一做两件事：把 api_access_key 设成测试值
   （否则 fail-secure 会 401）、清空 limiter 状态（否则用例之间互相把配额打满）。
3. 判别力是关键：不能只给所有请求都带上正确 Key 就完事。必须专门断言
   「不带 / 错 Key / 未配置」会 401、「超阈值」会 429、「非白名单 origin」拿不到
   CORS 头 —— 否则认证被误删时测试依然全绿，这就是假绿。
4. ORIGIN 从 settings 读，测试跟着白名单配置走，不写死一个可能过期的字符串。
"""

from types import SimpleNamespace                  # 标准库：6.1 用过的轻量假对象

import pytest                                      # 第三方：@pytest.fixture 装饰器
from fastapi.testclient import TestClient           # 第三方：进程内 HTTP 客户端

from api.app import app                            # 项目：FastAPI 实例
import api.app as app_module                       # 项目：patch get_agent 的落点
import api.security as security                    # 项目：patch limiter / RateLimiter
from data_qa_agent.config import settings          # 项目：patch 认证开关

KEY = "test-key"                                   # 测试用密钥，不是真实密钥
H = {"X-API-Key": KEY}                             # /ask 的通用请求头
ORIGIN = settings.allowed_origins.split(",")[0].strip()   # 跟着配置走，不写死 origin


@pytest.fixture(autouse=True)                      # autouse：本文件每个用例前自动执行
def _security_env(monkeypatch):
    """配好测试密钥 + 清空限流状态，保证用例互不污染。"""
    monkeypatch.setattr(settings, "api_access_key", KEY)  # 让认证通过
    security.limiter.reset()                             # 滑动窗口清零


class FakeAgent:                                   # 假 Agent：沿用 6.1 FakeCursor 的套路
    """只实现 ask() 真正用到的 invoke，并记录入参供断言。"""

    def __init__(self, answer="假答案"):            # 默认答案；以后可由测试覆盖
        self.answer = answer                        # 假答案内容
        self.calls = []                             # 记录每次 (payload, config)

    def invoke(self, payload, config=None):         # 与真 Agent 的调用签名保持一致
        self.calls.append((payload, config))        # 记下入参，断言 thread_id 时用
        return {"messages": [SimpleNamespace(content=self.answer)]}  # 最后一条 = 答案


@pytest.fixture                                    # 声明为 fixture：pytest 自动注入
def client(monkeypatch):                           # monkeypatch 也是 fixture，函数级自动还原
    fake = FakeAgent()                             # 每个测试新建一个，互不污染
    monkeypatch.setattr(app_module, "get_agent", lambda: fake)  # 换掉懒单例
    return TestClient(app_module.app), fake        # 返回 1 个 tuple，里面装 2 个值


# ---------- /health ----------

def test_health_returns_ok():               # pytest 自动收集 test_ 开头的函数
    c = TestClient(app)                     # 造客户端；传的是 app 对象，不是 URL
    r = c.get("/health")                    # 发 GET /health（进程内直接调 ASGI）
    assert r.status_code == 200             # 断言：HTTP 状态码必须是 200
    assert r.json() == {"status": "ok"}     # 断言：整个响应体全等，多一个字段都会红


def test_health_does_not_require_api_key(monkeypatch):
    """/health 刻意不挂认证：连服务端都没配密钥时也必须能探活。"""
    monkeypatch.setattr(settings, "api_access_key", None)  # 模拟「忘了配」
    r = TestClient(app).get("/health")      # 不带任何请求头
    assert r.status_code == 200             # 仍要 200，编排器才知道进程活着


# ---------- /ask 正常路径 ----------

def test_ask_returns_answer_and_thread_id(client):  # 参数名 = fixture 名，pytest 自动注入
    c, fake = client                                # 元组解包（6.4 的 verdict, note 同款）
    r = c.post("/ask", json={"question": "2024 年销售额是多少？"}, headers=H)  # 不传 thread_id
    assert r.status_code == 200                     # 成功响应
    body = r.json()                                 # 解析响应体
    assert body["answer"] == "假答案"               # 答案来自假 Agent，没调真 LLM
    tid = body["thread_id"]                         # 路由生成的会话 id
    assert isinstance(tid, str) and tid             # 必须是非空字符串
    assert len(fake.calls) == 1                     # 只 invoke 一次，没有重复调用
    payload, config = fake.calls[0]                 # 取出那次的 (payload, config)
    assert payload["messages"][0].content == "2024 年销售额是多少？"  # 问题原样传入
    assert config["configurable"]["thread_id"] == tid  # 关键：仓库钥匙 == 回传的 tid


def test_ask_reuses_thread_id_from_request(client):
    """带 thread_id 续问：路由必须原样用它，不能另生成 —— 多轮记忆靠这个。"""
    c, fake = client
    r = c.post("/ask", json={"question": "那 2023 年呢？", "thread_id": "demo-1"}, headers=H)
    assert r.status_code == 200
    assert r.json()["thread_id"] == "demo-1"       # 回传的还是原值
    assert fake.calls[0][1]["configurable"]["thread_id"] == "demo-1"


# ---------- 请求校验 ----------

def test_ask_rejects_missing_question(client):       # 请求体里没有 question
    c, fake = client                                  # 解包；这里要用到 fake.calls
    r = c.post("/ask", json={}, headers=H)            # 空 body（Key 带对，隔离掉认证变量）
    assert r.status_code == 422                       # Pydantic 校验失败 → 422
    assert fake.calls == []                           # 关键：根本没调用 Agent


def test_ask_rejects_empty_question(client):         # 字段在，但是空串
    c, fake = client
    r = c.post("/ask", json={"question": ""}, headers=H)  # 触发 min_length=1
    assert r.status_code == 422                       # 同样 422
    assert fake.calls == []                           # 同样没走到 Agent


# ---------- 异常映射 ----------

def test_ask_maps_exception_to_503(monkeypatch):     # 不带 client：自己造客户端
    def boom():                                       # 假 get_agent：一调用就炸
        raise RuntimeError("boom")                    # "boom" 是哨兵串，绝不能外泄
    monkeypatch.setattr(app_module, "get_agent", boom)  # 换掉懒单例
    r = TestClient(app_module.app).post("/ask", json={"question": "x"}, headers=H)
    assert r.status_code == 503                       # 8.2-2 的异常映射生效
    detail = r.json()["detail"]                       # 取出错误文本
    assert "RuntimeError" in detail                   # 只给类型名
    assert "boom" not in detail                       # 关键：哨兵串不回显
    assert "不给出结论" in detail                     # 兑现 FR-7 诚实边界


# ---------- 9.3 认证（反面路径才是判别力所在）----------

def test_ask_requires_api_key(client):
    c, fake = client
    r = c.post("/ask", json={"question": "x"})       # 故意不带 X-API-Key
    assert r.status_code == 401                       # 认证失败
    assert fake.calls == []                           # 没进 Agent，不花 API 额度


def test_ask_rejects_wrong_api_key(client):
    c, fake = client
    r = c.post("/ask", json={"question": "x"}, headers={"X-API-Key": "wrong"})
    assert r.status_code == 401
    assert fake.calls == []


def test_ask_fails_secure_when_key_unconfigured(client, monkeypatch):
    """服务端没配密钥时必须拒绝，而不是静默放行（fail-secure）。"""
    c, fake = client
    monkeypatch.setattr(settings, "api_access_key", None)  # 覆盖 autouse 设的值
    r = c.post("/ask", json={"question": "x"}, headers=H)  # 即使带了 Key 也不行
    assert r.status_code == 401
    assert fake.calls == []


# ---------- 9.3 限流 ----------

def test_ask_rate_limited_after_threshold(client, monkeypatch):
    """换成 limit=2 的小窗口，验证第 3 次被 429 挡下且带 Retry-After。"""
    c, fake = client
    monkeypatch.setattr(security, "limiter", security.RateLimiter(limit=2))
    for _ in range(2):
        assert c.post("/ask", json={"question": "x"}, headers=H).status_code == 200
    r = c.post("/ask", json={"question": "x"}, headers=H)  # 第 3 次
    assert r.status_code == 429
    assert "Retry-After" in r.headers                 # 标准响应头，前端会读
    assert len(fake.calls) == 2                       # 第 3 次没走到 Agent


# ---------- 9.3 CORS 白名单 ----------

def test_cors_preflight_allows_whitelisted_origin():
    """白名单 origin 的预检：放行 POST 与 X-API-Key 自定义头。"""
    r = TestClient(app).options(
        "/ask",
        headers={
            "Origin": ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-api-key",
        },
    )
    assert r.status_code == 200
    assert r.headers["access-control-allow-origin"] == ORIGIN  # 精确回显，不是 "*"
    allowed = r.headers.get("access-control-allow-headers", "").lower()
    assert "x-api-key" in allowed                   # 不显式放行，真实浏览器预检会失败


def test_cors_blocks_unknown_origin():
    """非白名单 origin：绝不能拿到 Access-Control-Allow-Origin。"""
    r = TestClient(app).options(
        "/ask",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-api-key",
        },
    )
    assert "access-control-allow-origin" not in r.headers


def test_cors_exposes_retry_after():
    """Expose-Headers 出现在普通响应（不是预检）里，前端 JS 才读得到等待秒数。"""
    r = TestClient(app).get("/health", headers={"Origin": ORIGIN})
    assert r.status_code == 200
    exposed = r.headers.get("access-control-expose-headers", "").lower()
    assert "retry-after" in exposed
