from langchain_core.messages import HumanMessage

from data_qa_agent.agent import build_agent


THREAD = {"configurable": {"thread_id": "cli-demo"}}

def main() -> None:
    agent = build_agent()
    print("数据问答 Agent 已就绪（输入 exit 退出，Ctrl+C 也可退出）")
    try:
        while True:
            question = input("\n你 > ").strip()
            if question.lower() in ("exit", "quit"):
                print("再见")
                break
            if not question:
                continue
            try:
                result = agent.invoke(
                    {"messages": [HumanMessage(content=question)]},
                    config=THREAD,
                )
                print("\nAgent >", result["messages"][-1].content)
            except Exception as exc:
                print(f"\n[错误] 查询失败（{type(exc).__module__}.{type(exc).__name__}），没有可用数据，不给出结论。")
                print("请检查 Docker 与网络后重试。")
    except KeyboardInterrupt:
        print("\n再见")


if __name__ == "__main__":
    main()