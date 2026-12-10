"""HTTP 服务入口：/health 健康检查 + /ask 数据问答。

设计思路（9.3 收口）：
1. 适配层：把 HTTP 请求翻译成 agent.invoke，业务逻辑一行不改。
2. Agent 只建一次：@lru_cache 懒单例；首次 /ask 才 build，/health 零外部依赖、缺 Key 也能起。
3. 安全边界只挂在 /ask 上：认证（X-API-Key）+ 限流（进程内滑窗）用 dependencies= 注入，
   不污染函数签名；/health 刻意不挂，健康检查要能在密钥未配置时也告诉编排器「进程活着」。
4. 顺序：限流在认证之前 —— 否则攻击者可以用无效 Key 无限次试探而不消耗配额（暴力破解）。
5. CORS 从 9.1 教学期的 "*" 收紧为配置化明确白名单。带自定义头 X-API-Key 时，
   allow_headers 必须显式放行它，否则浏览器 OPTIONS 预检会直接失败；
   expose_headers 放行 Retry-After，前端 JS 才能读到 429 的等待秒数。
6. 版本号与 pyproject.toml / src/data_qa_agent/__init__.py 三处同步（0.3.0）。
"""
from functools import lru_cache                     # 标准库：缓存函数结果
from uuid import uuid4                              # 标准库：生成随机会话 id

from fastapi import Depends, FastAPI, HTTPException  # Depends 用于把校验挂成路由依赖
from fastapi.middleware.cors import CORSMiddleware   # 处理浏览器同源策略与 OPTIONS 预检
from langchain_core.messages import HumanMessage     # 用户消息类型（cli.py 也在用）

from api.schemas import AskRequest, AskResponse, HealthResponse   # 8.1-2 的请求 / 响应契约
from api.security import enforce_rate_limit, verify_api_key       # 9.3 认证 + 限流
from data_qa_agent.agent import build_agent         # 8.2 起才引入 Agent
from data_qa_agent.config import settings           # 统一配置层，白名单从这里读


def _allowed_origins() -> list[str]:
    """把 .env 里逗号分隔的 origin 字符串转成列表，过滤空项。"""
    return [o.strip() for o in settings.allowed_origins.split(",") if o.strip()]


app = FastAPI(
    title="data-qa-agent API",
    version="0.3.0",                                # 与 pyproject.toml / __init__.py 保持一致
)

app.add_middleware(                                 # 给所有响应加 CORS 头
    CORSMiddleware,                                 # FastAPI 自带，不用装新依赖
    allow_origins=_allowed_origins(),               # 明确白名单，不再放行任意来源
    allow_methods=["GET", "POST", "OPTIONS"],       # 最小放行面；OPTIONS 是浏览器预检
    allow_headers=["Content-Type", "X-API-Key"],    # 显式放行自定义头，否则预检失败
    expose_headers=["Retry-After"],                 # 让浏览器 JS 能读到 429 的等待秒数
)


@lru_cache(maxsize=1)                               # 只缓存 1 个结果 = 单例
def get_agent():                                    # 首次调用才真正 build
    return build_agent()                            # 之后每次都返回同一个 Agent


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse()                         # 不挂任何安全依赖：探活零门槛


@app.post(                                          # POST 路由；响应按契约过滤
    "/ask",
    response_model=AskResponse,
    dependencies=[Depends(enforce_rate_limit), Depends(verify_api_key)],  # 先限流、后认证
)
def ask(req: AskRequest) -> AskResponse:
    tid = req.thread_id or str(uuid4())             # 没传就生成新会话 id
    try:                                            # 兜住所有下游异常
        result = get_agent().invoke(                # 拿单例，不重新 build
            {"messages": [HumanMessage(content=req.question)]},
            config={"configurable": {"thread_id": tid}},
        )
    except Exception as exc:                        # DB / LLM / 网络任何一环挂了
        raise HTTPException(                        # 转成明确的 HTTP 错误响应
            status_code=503,                       # 503 = 依赖暂时不可用，可稍后重试
            detail=f"查询失败（{type(exc).__name__}），本次没有取到任何数据，不给出结论。",
        ) from exc                                  # 保留原始异常链，只给服务端日志看
    answer = result["messages"][-1].content         # 最后一条 = 模型最终答案
    return AskResponse(answer=answer, thread_id=tid)  # 回传 tid，调用方才能续问
