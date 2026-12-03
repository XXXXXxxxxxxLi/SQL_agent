"""测试基础设施：用可控的假连接替换 psycopg.connect，全程离线。"""
from types import SimpleNamespace

import pytest

from data_qa_agent import db


class FakeCursor:
    """只实现 run_query 用到的四个动作。"""

    def __init__(self, columns, rows):
        self.description = [SimpleNamespace(name=c) for c in columns]
        self._rows = list(rows)
        self.executed_sql = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False          # 不吞异常，出错立刻暴露

    def execute(self, sql):
        self.executed_sql = sql

    def fetchmany(self, size):
        return self._rows[:size]


class FakeConn:
    """支持 with psycopg.connect(...) as conn。"""

    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def cursor(self):
        return self._cursor


@pytest.fixture
def fake_db(monkeypatch):
    """替换 db.psycopg.connect；返回 FakeCursor 供断言。"""
    def setup(columns, rows):
        cursor = FakeCursor(columns, rows)
        monkeypatch.setattr(db.psycopg, "connect", lambda *a, **k: FakeConn(cursor))
        return cursor
    return setup
