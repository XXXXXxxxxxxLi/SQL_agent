"""db.py 回归探针：只读白名单、no_data 信号、数据库层兜底。"""
import psycopg

from data_qa_agent.config import settings
from data_qa_agent.db import UnsafeSQLError, run_query


def show(label: str, sql: str) -> None:
    try:
        r = run_query(sql)
        print(f"[{label}] status={r.status} rows={r.row_count} cols={r.columns}")
        if r.rows:
            print(f"[{label}] data={r.rows}")
        if r.reason:
            print(f"[{label}] reason={r.reason}")
    except UnsafeSQLError as e:
        print(f"[{label}] REJECTED: {e}")


def main() -> None:
    show(
        "D-1",
        "SELECT p.category, SUM(o.amount) AS sales FROM orders o "
        "JOIN products p ON o.product_id = p.product_id "
        "WHERE EXTRACT(YEAR FROM o.order_date) = 2024 "
        "GROUP BY p.category ORDER BY sales DESC",
    )
    show("no_data", "SELECT * FROM orders WHERE order_id = -1")
    show("delete", "DELETE FROM orders WHERE order_id = 1")
    show("multi", "SELECT 1; DELETE FROM orders")
    show("comment", "SELECT 1 -- DELETE FROM orders")

    with psycopg.connect(settings.db_dsn) as conn:
        try:
            with conn.transaction(force_rollback=True):
                conn.execute("DELETE FROM orders WHERE order_id = 1")
            print("[db_layer] DANGER: 写操作竟然成功")
        except psycopg.errors.InsufficientPrivilege:
            print("[db_layer] OK: 绕过白名单后，数据库只读角色仍拒绝写入")


if __name__ == "__main__":
    main()
