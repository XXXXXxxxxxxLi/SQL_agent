import json
from decimal import Decimal
from datetime import date,datetime

from langchain_core.tools import tool

from data_qa_agent.db import run_query, UnsafeSQLError


def _json_default(value):
    """
    把 psycopg 的非 JSON 原生类型转成可序列化值。
    :param value:
    :return:
    """
    if isinstance(value,Decimal):
        return str(value)
    if isinstance(value,(date,datetime)):
        return value.isoformat()
    raise TypeError(f"unserializable:{type(value).__name__}")

@tool
def query_database(sql:str) -> str:
    """对本地示例库执行一条只读 PostgreSQL 查询。

    sql 必须是单条 SELECT / WITH 语句（PostgreSQL 方言）。
    返回 JSON 字符串，含 status / columns / rows / row_count；
    status=no_data 表示查询返回 0 行，需结合问题判断能否作答。
    """
    try:
        result = run_query(sql)
    except UnsafeSQLError:
        return json.dumps(
            {"status": "rejected", "reason": "只允许单条只读 SELECT / WITH 查询，请重写 SQL"},
            ensure_ascii=False,
        )
    except Exception as exc:
        return json.dumps(
            {"status": "error", "error_type": type(exc).__name__,
             "reason": "数据库暂时不可用，本次没有取到任何数据"},
            ensure_ascii=False,
        )
    payload = {
        "status": result.status,
        "columns": result.columns,
        "rows": result.rows,
        "row_count": result.row_count,
    }
    if result.reason:
        payload["reason"] = result.reason
    return json.dumps(payload,ensure_ascii=False,default=_json_default)