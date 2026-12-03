"""prompts.py 契约测试：防止改提示词时误删安全规则。"""
import pytest

from data_qa_agent import prompts


@pytest.mark.parametrize("num, anchor", [
    ("1. ", "只能通过 query_database"),
    ("2. ", "单条 PostgreSQL 16"),
    ("3. ", "status=no_data"),
    ("4. ", "status=rejected"),
    ("5. ", "row_count 达到上限"),
    ("6. ", "默认不展示 SQL"),
    ("7. ", "status=error"),
])
def test_all_seven_rules_present(num, anchor):
    assert num in prompts.RULES
    assert anchor in prompts.RULES


def test_system_prompt_composition():
    assert prompts.SYSTEM_PROMPT == prompts.RULES + "\n" + prompts.DB_SCHEMA


@pytest.mark.parametrize("signal", [
    "status=no_data", "status=rejected", "status=error",
])
def test_three_status_signals_documented(signal):
    assert signal in prompts.RULES


@pytest.mark.parametrize("anchor", [
    "SUM(orders.amount)", "EXTRACT(YEAR", "products.category", "16 笔订单",
])
def test_schema_anchors_present(anchor):
    assert anchor in prompts.DB_SCHEMA








