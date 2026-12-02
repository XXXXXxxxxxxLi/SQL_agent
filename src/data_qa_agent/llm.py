from langchain_openai import ChatOpenAI

from data_qa_agent.config import settings


def get_llm() -> ChatOpenAI:
    """
    构造确定性输出的LLM客户端
    配置参数模型
    :return:
    """
    return ChatOpenAI(
        model=settings.deepseek_model,
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
        temperature=0,
        timeout=30,
    )