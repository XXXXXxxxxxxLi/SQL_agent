"""API 数据形状层：只声明请求/响应长什么样，不做任何业务判断。

设计思路：
1. HTTP 与 Agent 之间的契约，不含数据库、不含 LLM、不调 build_agent()。
2. 用 Pydantic BaseModel 让 FastAPI 自动校验，缺字段/空串直接回 422。
3. 请求 thread_id 可缺省（路由生成）；响应 thread_id 必给（续接会话）。
4. 本文件不 import 任何项目模块，只依赖 pydantic。
"""

from pydantic import BaseModel,Field


class AskRequest(BaseModel):                   # 请求模型：POST /ask 的 body
    question: str = Field(                     # 必填：用户的问题
        ...,                                  # ... 表示「没有默认值 = 必填」
        min_length=1,                         # 最短 1 字符；空串会被拒
        max_length=500,                       # 最长 500 字符，防超长输入
    )
    thread_id: str | None = None               # 可选；None 时由路由生成一个新会话 id


class AskResponse(BaseModel):                  # 响应模型：200 时返回的 JSON 形状
    answer: str                                # Agent 生成的中文结论
    thread_id: str                             # 本次实际用的会话 id（必给，方便续问）


class HealthResponse(BaseModel):               # 响应模型：GET /health 的返回形状
    status: str = "ok"                         # 固定值；服务活着就返回 ok