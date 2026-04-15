#!/usr/bin/env python3
"""
测试推送到飞书
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from pusher import FeishuPusher

# 模拟选股结果
test_signals = [
    {
        "ts_code": "000001.SZ",
        "name": "平安银行",
        "strategy": "first_limit",
        "score": 85,
        "close": "11.05",
        "pct_chg": "10.02",
        "reason": ["首板涨停", "封单坚决", "成交额充足"]
    },
    {
        "ts_code": "002085.SZ",
        "name": "万丰奥威",
        "strategy": "continuous_limit",
        "score": 90,
        "close": "16.80",
        "pct_chg": "10.01",
        "reason": ["3连板", "换手充分"]
    },
    {
        "ts_code": "600519.SH",
        "name": "贵州茅台",
        "strategy": "dragon_tiger",
        "score": 75,
        "close": "1580.00",
        "pct_chg": "9.98",
        "reason": ["龙虎榜净买入", "净买入1250.5万", "涨停上榜"]
    }
]

pusher = FeishuPusher()
message = pusher.format_stock_message(test_signals, "2026-04-08")

print("="*60)
print("飞书推送消息预览")
print("="*60)
print(message)
print("="*60)
print("\n消息已保存到 last_push.txt")
