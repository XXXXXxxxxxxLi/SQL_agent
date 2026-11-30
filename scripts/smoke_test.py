"""环境冒烟：只读连接能查不能写，管理连接能连。"""
import psycopg

from data_qa_agent.config import settings

READONLY_DSN = settings.db_dsn
ADMIN_DSN = settings.db_dsn.replace("agent_readonly", "agent_admin")


def main() -> None:
    with psycopg.connect(READONLY_DSN) as conn:
        n = conn.execute("SELECT count(*) FROM orders").fetchone()[0]
        print(f"[OK] 只读连接可查询 orders = {n}")

        with conn.transaction(force_rollback=True):
            try:
                conn.execute("DELETE FROM orders WHERE order_id = 1")
                print("[FAIL] 只读连接竟然删成功了，权限配置有漏洞")
            except psycopg.errors.InsufficientPrivilege:
                print("[OK] 只读连接写入被拒（预期）")

    with psycopg.connect(ADMIN_DSN) as conn:
        who = conn.execute("SELECT current_user").fetchone()[0]
        print(f"[OK] 管理连接可用 current_user = {who}")


if __name__ == "__main__":
    main()
