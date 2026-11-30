"""一条命令重建示例库：schema.sql → seed.sql（可重复执行）"""
from pathlib import Path

import psycopg

from data_qa_agent.config import settings

SCRIPTS = Path(__file__).resolve().parent
ADMIN_DSN = settings.db_dsn.replace("agent_readonly", "agent_admin")


def main() -> None:
    with psycopg.connect(ADMIN_DSN) as conn:
        for name in ("schema.sql", "seed.sql"):
            conn.execute((SCRIPTS / name).read_text(encoding="utf-8"))
            print(f"[OK] {name}")
        row = conn.execute("SELECT count(*) FROM orders").fetchone()
        print("[OK] orders =", row[0])


if __name__ == "__main__":
    main()
