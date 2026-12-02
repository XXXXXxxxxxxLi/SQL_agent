from langchain_openai import ChatOpenAI
from rich import print   as rprint
from data_qa_agent.config import settings

llm = ChatOpenAI(
    model=settings.deepseek_model,
    api_key=settings.deepseek_api_key,
    base_url=settings.deepseek_base_url,
    temperature=0,
    timeout=30,
)

response = llm.invoke("只回复两个字：正常")
print("[OK] type =", type(response).__name__)
print("[OK] content =", response.content)
print("[OK] usage =", response.usage_metadata)
print("[OK] metadata_keys =", sorted(response.response_metadata.keys()))
rprint(response)