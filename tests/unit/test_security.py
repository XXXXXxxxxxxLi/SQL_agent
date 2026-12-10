"""api/security.py 单元测试：直接调函数，不经 HTTP，验证边界逻辑本身。

设计思路：
1. 集成测试证明「依赖挂上了」，单元测试证明「逻辑算对了」——两者不能互相代替。
2. 时钟用 monkeypatch 注入一个假 time 对象，才能不 sleep 60 秒就验证滑动窗口过期；
   替换整个模块引用而不是改真 time 模块，避免影响 pytest / httpx 自己。
3. 直接调 verify_api_key(x_api_key=...) 时，关键字参数会覆盖 Header(...) 默认值，
   这是「依赖写成普通函数」带来的可测性红利。
"""

from types import SimpleNamespace                  # 标准库：造一个假的 time 模块

import pytest                                      # 第三方：parametrize / raises
from fastapi import HTTPException                  # 第三方：安全依赖抛的标准异常

import api.security as security                    # 项目：被测模块
from data_qa_agent.config import settings          # 项目：patch 认证开关

KEY = "unit-test-key"                              # 测试用密钥，不是真实密钥


@pytest.fixture(autouse=True)                      # 每个用例前把服务端密钥配好
def _default_key(monkeypatch):
    monkeypatch.setattr(settings, "api_access_key", KEY)


# ---------- verify_api_key ----------

def test_verify_api_key_accepts_correct_key():
    assert security.verify_api_key(x_api_key=KEY) is None  # 通过时返回 None，不抛异常


@pytest.mark.parametrize("given", [None, "", "wrong-key", KEY.upper()])
def test_verify_api_key_rejects_bad_key(given):
    """缺失 / 空串 / 错值 / 大小写不同，一律 401。"""
    with pytest.raises(HTTPException) as ei:       # 捕获异常对象，才能查 status_code
        security.verify_api_key(x_api_key=given)
    assert ei.value.status_code == 401


def test_verify_api_key_fails_secure_when_unconfigured(monkeypatch):
    """没配密钥 = 拒绝，而不是放行；detail 要说明是服务端没配。"""
    monkeypatch.setattr(settings, "api_access_key", None)
    with pytest.raises(HTTPException) as ei:
        security.verify_api_key(x_api_key=KEY)     # 即便客户端带了「对」的 Key 也不行
    assert ei.value.status_code == 401
    assert "未配置" in ei.value.detail


# ---------- RateLimiter ----------

def test_rate_limiter_allows_up_to_limit():
    lim = security.RateLimiter(limit=2)
    lim.check("1.2.3.4")                          # 第 1 次
    lim.check("1.2.3.4")                          # 第 2 次仍在阈值内，不抛


def test_rate_limiter_blocks_over_limit():
    lim = security.RateLimiter(limit=2)
    lim.check("1.2.3.4")
    lim.check("1.2.3.4")
    with pytest.raises(HTTPException) as ei:       # 第 3 次超限
        lim.check("1.2.3.4")
    assert ei.value.status_code == 429
    assert "Retry-After" in ei.value.headers       # 429 必须带重试提示
    assert int(ei.value.headers["Retry-After"]) >= 1


def test_rate_limiter_window_expires(monkeypatch):
    """注入假时钟：时间前进 61 秒后旧记录被淘汰，配额恢复。"""
    clock = SimpleNamespace(now=1000.0)            # 可变容器，闭包里能读到最新值
    monkeypatch.setattr(security, "time", SimpleNamespace(monotonic=lambda: clock.now))
    lim = security.RateLimiter(limit=2, window_seconds=60)
    lim.check("1.2.3.4")                          # t=1000
    lim.check("1.2.3.4")                          # t=1000
    with pytest.raises(HTTPException):             # 第 3 次被挡
        lim.check("1.2.3.4")
    clock.now = 1061.0                            # 前进 61 秒 > 60 秒窗口
    lim.check("1.2.3.4")                          # 不抛 = 滑窗淘汰生效


def test_rate_limiter_isolates_ips():
    lim = security.RateLimiter(limit=1)
    lim.check("1.1.1.1")                          # A 用掉自己的 1 次
    lim.check("2.2.2.2")                          # B 不该被 A 挤掉
    with pytest.raises(HTTPException):             # A 的第二次才该被挡
        lim.check("1.1.1.1")


def test_rate_limiter_reset():
    """reset 是测试隔离的开关：清状态后配额恢复。"""
    lim = security.RateLimiter(limit=1)
    lim.check("1.1.1.1")
    with pytest.raises(HTTPException):
        lim.check("1.1.1.1")
    lim.reset()
    lim.check("1.1.1.1")                          # 不抛 = reset 生效
