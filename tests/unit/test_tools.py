"""tools.py 单元测试：类型归一化 + 四种 status 分支，全程离线。"""
import json
from datetime import date, datetime
from decimal import Decimal

import pytest

from data_qa_agent import tools
from data_qa_agent.db import QueryResult, UnsafeSQLError
@pytest.fixture
def patch_run_query(monkeypatch):
    """把 tools.run_query 换成可控假函数。注意落点是 tools，不是 db。"""
    def setup(result=None,exc=None):
        def fake(sql):
            if exc is not None:
                raise exc
            return result
        monkeypatch.setattr(tools,"run_query",fake)

    return setup

def _call(sql="SELECT 1"):
    """走真实工具入口；能 json.loads 成功本身就证明返回的是合法 JSON 字符串。"""
    return json.loads(tools.query_database.invoke({"sql": sql}))

@pytest.mark.parametrize("value, expected", [
    (Decimal("3019.00"), "3019.00"),
    (date(2024, 3, 15), "2024-03-15"),
    (datetime(2024, 3, 15, 9, 30), "2024-03-15T09:30:00"),
])
def test_json_default_known_types(value, expected):
    assert tools._json_default(value) == expected


def test_json_default_unknown_type_raises():
    with pytest.raises(TypeError, match="unserializable"):
        tools._json_default(object())


def test_query_database_ok(patch_run_query):
    patch_run_query(QueryResult("ok", ["n"], [(7,)], 1))
    assert _call() == {
        "status": "ok", "columns": ["n"], "rows": [[7]], "row_count": 1,
    }


def test_query_database_normalizes_decimal_and_date(patch_run_query):
    patch_run_query(
        QueryResult("ok", ["amount", "d"],
                    [(Decimal("3019.00"), date(2024, 3, 15))], 1)
    )
    rows = _call()["rows"]
    assert rows == [["3019.00", "2024-03-15"]]
    assert isinstance(rows[0][0], str)


def test_query_database_no_data(patch_run_query):
    patch_run_query(
        QueryResult("no_data", ["n"], [], 0, "查询返回 0 行，数据不足以支撑结论")
    )
    payload = _call()
    assert payload["status"] == "no_data"
    assert payload["rows"] == [] and payload["row_count"] == 0
    assert "数据不足" in payload["reason"]


def test_query_database_rejected(patch_run_query):
    patch_run_query(exc=UnsafeSQLError("含被禁止的关键字"))
    payload = _call("DELETE FROM orders")
    assert payload["status"] == "rejected"
    assert "含被禁止的关键字" not in payload["reason"]


def test_query_database_error(patch_run_query):
    patch_run_query(exc=RuntimeError("db down"))
    payload = _call()
    assert payload["status"] == "error"
    assert payload["error_type"] == "RuntimeError"
    assert "db down" not in payload["reason"]
    assert "没有取到任何数据" in payload["reason"]