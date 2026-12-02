import re
from dataclasses import dataclass
import psycopg
from typing import Literal
from data_qa_agent.config import settings

MAX_ROWS = 50
_BAD = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|copy|set|do|call|into)\b",
    re.IGNORECASE,
)

@dataclass
class QueryResult:
    status:Literal["ok","no_data"]
    columns:list[str]
    rows:list[tuple]
    row_count:int
    reason:str | None=None


class UnsafeSQLError(ValueError):
    """
    SQL未通过只读白名单
    """

def validate_readonly(sql:str)->None:
    """
    应用层护栏：只放行单挑SELECT/with查询
    :param sql:
    :return:
    """
    s = sql.strip().rstrip(";").strip()
    if not re.match(r"^(select|with)\b",s,re.IGNORECASE):
        raise UnsafeSQLError("只允许 SELECT / WITH 查询")
    if _BAD.search(s) or ";" in s or "--" in s or "/*" in s:
        raise UnsafeSQLError("含被禁止的关键字、多语句或注释")


def run_query(sql: str) -> QueryResult:
    """执行只读 SQL；空结果标记 no_data，供编排层判断是否拒答。"""
    validate_readonly(sql)
    with psycopg.connect(settings.db_dsn, connect_timeout=3) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            columns = [c.name for c in cur.description]
            rows = cur.fetchmany(MAX_ROWS)
    if not rows:
        return QueryResult("no_data", columns, [], 0, "查询返回 0 行，数据不足以支撑结论")
    return QueryResult("ok", columns, rows, len(rows))