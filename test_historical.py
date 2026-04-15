#!/usr/bin/env python3
"""
测试历史数据选股
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from strategy import StockStrategy
from pusher import FeishuPusher
from datetime import datetime

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

def test_yesterday():
    """测试昨天数据"""
    ds = TushareDataSource(TOKEN)
    strategy = StockStrategy(ds)
    
    # 获取昨天日期
    yesterday = ds.get_trade_date(-1)
    print(f"测试日期: {yesterday}")
    
    # 获取涨停数据
    limit_list = ds.get_limit_list(yesterday)
    print(f"涨停数据: {len(limit_list)} 条")
    
    if limit_list:
        print("\n前5条涨停:")
        for item in limit_list[:5]:
            print(f"  {item.get('ts_code')} {item.get('name')}: {item.get('pct_chg')}% 连板{item.get('limit_times')}天")
    
    # 选股
    print("\n执行选股策略...")
    signals = strategy.select_stocks(yesterday, top_n=10)
    
    print(f"\n选出 {len(signals)} 只标的:")
    for s in signals:
        print(f"\n  [{s.strategy}] {s.name} ({s.ts_code})")
        print(f"   评分: {s.score}/100")
        print(f"   现价: {s.data.get('close')}  涨幅: {s.data.get('pct_chg')}%")
        print(f"   理由: {'; '.join(s.reason)}")
    
    return signals

if __name__ == "__main__":
    signals = test_yesterday()
    
    # 测试格式化消息
    if signals:
        pusher = FeishuPusher()
        signal_dicts = [s.to_dict() for s in signals]
        message = pusher.format_stock_message(signal_dicts, "2026-04-07")
        print("\n" + "="*50)
        print("格式化消息预览:")
        print("="*50)
        print(message)
