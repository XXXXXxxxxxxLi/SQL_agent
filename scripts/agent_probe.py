"""Agent 冒烟：D-1 正常问答、D-6 数据不足拒答、多轮上下文记忆。"""
from langchain_core.messages import HumanMessage

from data_qa_agent.agent import build_agent

THREAD = {"configurable": {"thread_id": "demo-1"}}


def ask(agent, question: str) -> None:
    print("\nQ:", question)
    result = agent.invoke(
        {"messages": [HumanMessage(content=question)]},
        config=THREAD,
    )
    messages = result["messages"]
    print("A:", messages[-1].content)
    print(f"   [history_len={len(messages)}]")


def main() -> None:
    agent = build_agent()
    ask(agent, "2024 年各品类的销售额分别是多少？")
    ask(agent, "2022 年的销售额同比如何？")
    ask(agent, "那同比呢？")


if __name__ == "__main__":
    main()
