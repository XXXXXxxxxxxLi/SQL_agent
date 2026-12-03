"""db.py 单元测试（6.1 起逐步扩充）。"""
import pytest

from data_qa_agent.db import MAX_ROWS, UnsafeSQLError, run_query, validate_readonly



def test_fake_db_smoke(fake_db):
    cur = fake_db(["n"], [(16,)])
    result = run_query("SELECT count(*) FROM orders")
    assert result.status == "ok"
    assert result.columns == ["n"]
    assert result.rows == [(16,)]
    assert cur.executed_sql == "SELECT count(*) FROM orders"

@pytest.mark.parametrize("sql", [
    "SELECT count(*) FROM orders",
    "SELECT p.category, SUM(o.amount) FROM orders o JOIN products p ON o.product_id = p.product_id GROUP BY p.category",
    "WITH t AS (SELECT 1 AS n) SELECT n FROM t",
])
def test_validate_readonly_allows(sql):
    validate_readonly(sql)          # 不抛异常即通过


@pytest.mark.parametrize("sql", [
    "DELETE FROM orders",
    "INSERT INTO orders VALUES (1)",
    "UPDATE orders SET amount = 0",
    "DROP TABLE orders",
    "SELECT 1; SELECT 2",
    "SELECT 1 -- 注释",
    "SELECT 1 /* 注释 */",
    "SELECT * INTO tmp FROM orders",
])
def test_validate_readonly_rejects(sql):
    with pytest.raises(UnsafeSQLError):
        validate_readonly(sql)


def test_run_query_no_data(fake_db):
    fake_db(["n"], [])
    result = run_query("SELECT n FROM t WHERE n < 0")
    assert result.status == "no_data"
    assert result.rows == [] and result.row_count == 0
    assert result.reason is not None


def test_run_query_truncates_at_max_rows(fake_db):
    rows = [(i,) for i in range(MAX_ROWS + 10)]
    fake_db(["n"], rows)
    result = run_query("SELECT n FROM t")
    assert result.status == "ok"
    assert result.row_count == MAX_ROWS
    assert result.rows == rows[:MAX_ROWS]

