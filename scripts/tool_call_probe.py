from langchain_core.tools import tool
from rich import print as rprint
from data_qa_agent.llm import get_llm


@tool
def add(a:int, b:int)->int:
    """
    计算两个整数之和
    :param a:
    :param b:
    :return:
    """
    return a+b

def main()->None:
    llm = get_llm()
    bound = llm.bind_tools([add])
    resp = bound.invoke("请计算3加5等于多少？")
    print("[OK] type =", type(resp).__name__)
    print("[OK] content =", repr(resp.content))
    print("[OK] tool_calls =", resp.tool_calls)
    print("[OK] invalid_tool_calls =", resp.invalid_tool_calls)
    rprint(resp)

if __name__ == "__main__":
    main()