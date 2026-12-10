"""API 集成测试：用 TestClient 在进程内打 HTTP 路由，全程离线。

设计思路：
1. 不真连库、不真调 LLM —— 8.3-2 起用 monkeypatch 把 get_agent 换成假 Agent。
2. 8.3-1 只测 /health：它零外部依赖，连 mock 都不需要，先证明测试链路通。
3. 先跑通 1 个测试，再一小节一小节加 /ask、422、503，每节独立验证。
"""

from types import SimpleNamespace                  # 标准库：6.1 用过的轻量假对象

import pytest                                      # 第三方：@pytest.fixture 装饰器
from fastapi.testclient import TestClient           # 第三方：进程内 HTTP 客户端

from api.app import app                            # 项目：8.3-1 的 FastAPI 实例
import api.app as app_module                       # 项目：8.3-2 patch 的落点


def test_health_returns_ok():               # pytest 自动收集 test_ 开头的函数
    c = TestClient(app)                     # 造客户端；传的是 app 对象，不是 URL
    r = c.get("/health")                    # 发 GET /health（进程内直接调 ASGI）
    assert r.status_code == 200             # 断言：HTTP 状态码必须是 200
    assert r.json() == {"status": "ok"}     # 断言：整个响应体全等，多一个字段都会红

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


def test_ask_returns_answer_and_thread_id(client):  # 参数名 = fixture 名，pytest 自动注入
    c, fake = client                                # 元组解包（6.4 的 verdict, note 同款）
    r = c.post("/ask", json={"question": "2024 年销售额是多少？"})  # 故意不传 thread_id
    assert r.status_code == 200                     # 成功响应
    body = r.json()                                 # 解析响应体
    assert body["answer"] == "假答案"               # 答案来自假 Agent，没调真 LLM
    tid = body["thread_id"]                         # 路由生成的会话 id
    assert isinstance(tid, str) and tid             # 必须是非空字符串
    assert len(fake.calls) == 1                     # 只 invoke 一次，没有重复调用
    payload, config = fake.calls[0]                 # 取出那次的 (payload, config)
    assert payload["messages"][0].content == "2024 年销售额是多少？"  # 问题原样传入
    assert config["configurable"]["thread_id"] == tid  # 关键：仓库钥匙 == 回传的 tid

def test_ask_rejects_missing_question(client):       # 请求体里没有 question
    c, fake = client                                  # 解包；这里要用到 fake.calls
    r = c.post("/ask", json={})                       # 空 body
    assert r.status_code == 422                       # Pydantic 校验失败 → 422
    assert fake.calls == []                           # 关键：根本没调用 Agent


def test_ask_rejects_empty_question(client):         # 字段在，但是空串
    c, fake = client
    r = c.post("/ask", json={"question": ""})         # 触发 min_length=1
    assert r.status_code == 422                       # 同样 422
    assert fake.calls == []                           # 同样没走到 Agent


def test_ask_maps_exception_to_503(monkeypatch):     # 不带 client：见设计点
    def boom():                                       # 假 get_agent：一调用就炸
        raise RuntimeError("boom")                    # "boom" 是哨兵串，绝不能外泄
    monkeypatch.setattr(app_module, "get_agent", boom)  # 换掉懒单例
    c = TestClient(app_module.app)                    # 自己造客户端
    r = c.post("/ask", json={"question": "x"})        # 触发异常
    assert r.status_code == 503                       # 8.2-2 的异常映射生效
    detail = r.json()["detail"]                       # 取出错误文本
    assert "RuntimeError" in detail                   # 只给类型名
    assert "boom" not in detail                       # 关键：哨兵串不回显
    assert "不给出结论" in detail                     # 兑现 FR-7 诚实边界
