"""Agent 编排层：把模型、工具、提示词和记忆组装成可运行的 Agent。"""
from langchain.agents import create_agent
from langgraph.checkpoint.memory import MemorySaver

from data_qa_agent.llm import get_llm
from data_qa_agent.tools import query_database
from data_qa_agent.prompts import SYSTEM_PROMPT

def build_agent():
    """构造并返回带多轮记忆的只读数据问答 Agent。

    返回 LangGraph 的 CompiledStateGraph，可 .invoke() / .stream()。
    这里刻意不写返回类型注解：create_agent 的返回类型来自 LangGraph 内部，
    导入路径会随版本变动，先跑通比类型好看重要。
    """
    return  create_agent(
        model= get_llm(),
        tools=[query_database],
        system_prompt=SYSTEM_PROMPT,
        checkpointer=MemorySaver(),

    )