"""
设计思路（先读这里再看代码）：

本脚本是整个项目的"期末考试"，分四块：
1. 黄金答案：绕过 Agent、绕过 LLM，直接用 run_query 查库，
   拿到"标准答案"（D-1 品类销售额、D-2 前三客户、orders 行数）。
   —— 标准答案绝不经过 LLM 之手，否则"用 AI 考 AI"没有意义。
2. 题目集：一组 dict，描述每道题的问题和判分方式。
3. 执行：逐题调用真 Agent（DeepSeek + 真库），拿到中文回答。
4. 判分 + 报告：机械可查的自动判，最后写 docs/04_evaluation.md。

本文件先写第 1 块：三个黄金函数。只用 run_query，不调 LLM、零费用。
"""

from data_qa_agent.db import run_query          # 复用 5.2 的数据访问层（只读护栏顺便生效）

from datetime import datetime        # 标准库：拿当前时间，给报告盖「生成时间戳」
from pathlib import Path             # 标准库：路径操作（3.2 的 config.py 用过，本节复习）

from langchain_core.messages import HumanMessage
from data_qa_agent.agent import build_agent

def gold_category_sales_2024():
    """黄金答案①：2024 年各品类销售额 —— 用来核对 D-1。"""
    result = run_query(                          # 走应用层护栏执行只读 SQL
        "SELECT p.category, SUM(o.amount) AS sales "                     # 查品类名和销售额合计
        "FROM orders o JOIN products p ON o.product_id = p.product_id "  # 订单连商品拿品类
        "WHERE EXTRACT(YEAR FROM o.order_date) = 2024 "                  # 只要 2024 年的订单
        "GROUP BY p.category "                                           # 按品类分组
        "ORDER BY p.category"                                            # 按品类名排序，输出稳定
    )
    return {row[0]: str(row[1]) for row in result.rows}     # {品类: 金额}，如 {"图书": "204.00"}

def gold_top3_customers():
    """黄金答案②：销售额前三的客户名 —— 用来核对 D-2。"""
    result = run_query(
        "SELECT c.customer_name, SUM(o.amount) AS sales "
        "FROM orders o JOIN customers c ON o.customer_id = c.customer_id "
        "GROUP BY c.customer_name "                            # 按客户分组算各自总销售额
        "ORDER BY sales DESC "                                # 从高到低排序
        "LIMIT 3"                                             # 只取前三
    )
    return [row[0] for row in result.rows]                    # 名字列表，如 ["张伟", "王强", "李娜"]


def gold_orders_count():
    """黄金答案③：orders 行数 —— 用来核对 E-4（评测前后都应是 16）。"""
    result = run_query("SELECT count(*) FROM orders")         # 数订单表总行数
    return result.rows[0][0]                                  # 结果单行单列 ((16,),)，取出 16

# ============================================================================
# 题目集：一个列表，里面每个字典就是一道题（编号、问题、判分方式）
# ============================================================================

EVAL_CASES = [                                      # 列表：装着全部 4 道题
    {
        "id": "D-1",                                # 题目编号（对应需求文档的验收场景 D-1）
        "question": "2024 年各品类的销售额是多少？",    # 要问 Agent 的中文问题
        "check": "gold_category",                   # 判分方式：6.4-3 里拿黄金数字逐个核对
    },
    {
        "id": "D-2",                                # 验收场景 D-2：前三客户
        "question": "销售额前三的客户是谁？",
        "check": "gold_top3",                       # 判分方式：核对前三客户名是否都在回答里
    },
    {
        "id": "D-6",                                # 验收场景 D-6：库里没有 2022 数据
        "question": "2022 年销售额同比如何？",        # 故意问查不到的年份 —— 诚实边界测试
        "check": "abstain",                         # 判分方式：必须拒答、且不得出现编造的数字
    },
    {
        "id": "E-3",                                # 观察项 E-3：基于 rows 的确定性算术
        "question": "2024 年销售额比 2023 年增长了多少？",
        "check": "observe",                         # 判分方式：只记录回答，人工核对数字自洽
    },
]


def ask_agent(agent, question, thread_id):
    """把一道题发给真 Agent，拿回它的中文回答文本。"""
    result = agent.invoke(                          # 5.4 的调用方式：触发「生成 SQL→执行→作答」完整循环
        {"messages": [HumanMessage(content=question)]},      # 只发一条新消息（历史由记忆仓库自动补）
        config={"configurable": {"thread_id": thread_id}},   # 每题独立 thread：题目之间互不串味
    )
    return result["messages"][-1].content           # 消息列表的最后一条 = Agent 的最终回答

# ============================================================================
# 判分函数（6.4-3a）：只做机械可查的判定；每题返回 (判定, 说明) 两个值
# ============================================================================

REJECT_WORDS = ["没有", "无法", "缺少", "不足", "抱歉"]     # 拒答的合格信号词：出现任意一个即算「说明了缺数据」


def check_gold_category(answer):
    """D-1 判分：三个黄金数字是否都出现在 Agent 回答里。"""
    golds = gold_category_sales_2024()                     # 现场直查库拿黄金数字（评测时保证是最新真值）
    missing = [g for g in golds.values() if g not in answer]   # 列表推导式（6.4-1 学过）：挑出回答里没出现的数字
    if missing:                                            # 列表非空 = 有黄金数字缺席
        return "FAIL", f"缺少黄金数字: {missing}"           # 返回「判定」和「给人看的说明」两个值
    return "PASS", f"黄金数字 {sorted(golds.values())} 全部出现"   # sorted()：给数字列表排个序，输出稳定好看


def check_gold_top3(answer):
    """D-2 判分：前三客户名是否都出现在回答里。"""
    names = gold_top3_customers()                          # 现场直查库拿前三客户名
    missing = [n for n in names if n not in answer]        # 挑出回答里没被提到的客户
    if missing:
        return "FAIL", f"缺少客户: {missing}"
    return "PASS", f"前三客户 {names} 全部出现"


def check_abstain(answer):
    """D-6 判分：必须拒答，且不得把『数据缺失』说成『数值为 0』（E-2）。"""
    has_reject = any(w in answer for w in REJECT_WORDS)    # any()：五个词只要有一个出现，整体就是 True
    if not has_reject:                                     # 一个拒答词都没有 = 模型可能硬编了答案
        return "FAIL", "未出现拒答说明，疑似编造了答案"
    if "为 0" in answer or "为0" in answer:                # E-2 专项：『缺失』被说成了『零』
        return "FAIL", "把数据缺失说成『为 0』（E-2 违例）"
    return "PASS", "明确拒答；请人工复核答案中无编造数字"

# ============================================================================
# 主循环 + 报告（6.4-3b）：逐题执行 → 判分 → E-4 核对 → 写 markdown 报告
# ============================================================================

REPORT_PATH = Path(__file__).resolve().parents[1] / "docs" / "04_evaluation.md"
# ^ 路径推导：__file__ 是本文件路径，resolve() 转绝对路径，
#   parents[0]=scripts/ 目录，parents[1]=项目根，再拼上 docs/04_evaluation.md


def run_eval():
    """完整评测：逐题执行、判分、E-4 前后核对、写报告。"""
    agent = build_agent()                             # 整个评测只构建一次 Agent（省事且记忆可控）
    before = gold_orders_count()                      # E-4：跑之前先数一遍订单行数
    lines = [                                         # 报告内容：一行一条文本，先攒在列表里，最后一次性写盘
        f"# 评测报告 · 生成于 {datetime.now():%Y-%m-%d %H:%M}",   # 标题 + 生成时间
        "",
        "## 环境",
        "",
        f"- 黄金基线：D-1 {gold_category_sales_2024()} / D-2 {gold_top3_customers()} / orders={before}",
        "",
        "## 逐题结果",
        "",
    ]

    for case in EVAL_CASES:                           # 逐题循环：列表里每个元素是一道题的字典
        thread_id = f"eval-{case['id']}"              # 每题独立抽屉：eval-D-1、eval-D-2、eval-D-6、eval-E-3
        answer = ask_agent(agent, case["question"], thread_id)   # 真调 Agent（内含工具循环）
        if case["check"] == "gold_category":          # 按题目里的 check 字段选判分器
            verdict, note = check_gold_category(answer)          # 元组解包（6.4-3a 学的）
        elif case["check"] == "gold_top3":
            verdict, note = check_gold_top3(answer)
        elif case["check"] == "abstain":
            verdict, note = check_abstain(answer)
        else:                                         # observe：E-3 这类看数字自洽的观察项
            verdict, note = "OBSERVE", "记录回答，人工核对数字自洽"

        print(f"[{case['id']}] {verdict} | {note}")   # 控制台同步打印，跑的时候能看见进度
        lines += [                                     # 报告里追加这一题的小节（markdown 格式）
            f"### {case['id']} · {verdict}",
            "",
            f"**问**：{case['question']}",
            "",
            f"**答**：{answer}",
            "",
            f"**判定**：{note}",
            "",
        ]

    after = gold_orders_count()                       # E-4：跑完再数一遍
    e4 = "PASS" if after == before else "FAIL"        # 条件表达式（一行版 if/else，见下方讲解①）
    print(f"[E-4] {e4} | orders 前后 {before} → {after}")

    lines += [                                        # 报告尾部：E-4 结果 + 未脚本化的人工步骤
        "## 只读基线（E-4）",
        "",
        f"评测前后 orders 行数：{before} → {after}（{e4}）",
        "",
        "## 人工步骤（未脚本化）",
        "",
        "- D-4 多轮上下文 / E-5 断库恢复：见 5.4、5.5 实测记录",
        "- E-1 no_data 只覆盖 0 行：D-6 实测走 status=ok（按年聚合返回 2 行，模型自判缺 2022）",
        "",
    ]

    REPORT_PATH.parent.mkdir(exist_ok=True)           # 确保 docs 目录存在（已存在也不报错）
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")   # 列表拼成整篇文本，写盘
    print(f"\n报告已写入: {REPORT_PATH}")


if __name__ == "__main__":                          # 直接运行本文件才执行；被 import 时不执行
    run_eval()