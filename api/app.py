"""HTTP 服务入口：/health 健康检查 + /ask 数据问答。

设计思路：
1. 适配层：把 HTTP 请求翻译成 agent.invoke，不含业务逻辑。
2. Agent 只建一次（MemorySaver 是内存仓库，重建会丢多轮上下文）。
3. @lru_cache 懒单例：首次 /ask 才 build，/health 仍零外部依赖。
4. thread_id 缺省则生成 uuid，响应回传，调用方据此续接会话。
"""
from functools import lru_cache                     # 标准库：缓存函数结果
from uuid import uuid4                              # 标准库：生成随机会话 id

from fastapi import FastAPI, HTTPException         # 新增 HTTPException：转成明确的 HTTP 错误
from langchain_core.messages import HumanMessage    # 用户消息类型（cli.py 也在用）

from api.schemas import AskRequest, AskResponse, HealthResponse   # 8.1-2 的契约
from data_qa_agent.agent import build_agent         # 8.2 起才引入 Agent

app = FastAPI(
    title="data-qa-agent API",
    version="0.2.0",                                # 与 pyproject.toml / __init__.py 保持一致
)


@lru_cache(maxsize=1)                               # 只缓存 1 个结果 = 单例
def get_agent():                                    # 首次调用才真正 build
    return build_agent()                            # 之后每次都返回同一个 Agent


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse()


@app.post("/ask", response_model=AskResponse)        # POST 路由；响应按契约过滤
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
