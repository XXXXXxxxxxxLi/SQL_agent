"""HTTP 边界的安全能力：访问密钥校验 + 进程内滑动窗口限流。

设计思路：
1. 认证与限流不写进 app.py —— 一个模块一件事，便于单独测试、单独替换。
2. 密钥用常量时间比较（hmac.compare_digest），避免时序侧信道泄露。
3. 限流是「进程内」实现：多 worker / 重启会清零，生产要换 Redis 或网关层。
4. 配置全部从 config.settings 读，不硬编码任何密钥、域名或阈值。
5. 没配密钥时 fail-secure（拒绝所有 /ask），不是 fail-open（静默放行）。
"""
from collections import defaultdict, deque        # 按 IP 存时间戳队列
import hmac                                     # 常量时间比较，防时序攻击
import threading                                # uvicorn 可能多线程，计数要加锁
import time                                     # 单调时钟，不受系统时间回拨影响

from fastapi import Header, HTTPException, Request  # 依赖注入与 HTTP 错误

from data_qa_agent.config import settings       # 统一配置层


def verify_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    """校验请求头 X-API-Key；缺失、未配置或不一致一律 401。"""
    expected = settings.api_access_key          # 从 .env 读，不硬编码
    if not expected:                            # 服务端没配密钥：拒绝，不放行
        raise HTTPException(status_code=401, detail="服务端未配置访问密钥，拒绝请求")
    if not x_api_key or not hmac.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=401, detail="访问密钥无效")


class RateLimiter:
    """按客户端 IP 的滑动窗口限流；线程安全，测试可重置。"""

    def __init__(self, limit: int, window_seconds: int = 60):
        self.limit = limit                      # 窗口内允许的最大请求数
        self.window = window_seconds            # 窗口长度（秒）
        self._hits: dict[str, deque[float]] = defaultdict(deque)  # IP → 时间戳队列
        self._lock = threading.Lock()           # 保护共享字典

    def reset(self) -> None:
        """测试用：清空状态，避免用例之间互相污染。"""
        with self._lock:
            self._hits.clear()

    def check(self, client_ip: str) -> None:
        """超过阈值抛 429，并按标准带上 Retry-After 响应头。"""
        now = time.monotonic()                  # 单调时钟，系统改时间不影响
        with self._lock:
            q = self._hits[client_ip]           # 取该 IP 的时间戳队列
            while q and now - q[0] >= self.window:
                q.popleft()                     # 淘汰窗口外的旧记录
            if len(q) >= self.limit:            # 已达上限
                retry = max(1, int(self.window - (now - q[0])) + 1)  # 还要等几秒
                raise HTTPException(
                    status_code=429,
                    detail="请求过于频繁，请稍后再试",
                    headers={"Retry-After": str(retry)},
                )
            q.append(now)                       # 记录本次请求


limiter = RateLimiter(limit=settings.rate_limit_per_minute)  # 模块级单例


def enforce_rate_limit(request: Request) -> None:
    """FastAPI 依赖：取客户端 IP 后交给限流器。"""
    client_ip = request.client.host if request.client else "unknown"
    limiter.check(client_ip)
