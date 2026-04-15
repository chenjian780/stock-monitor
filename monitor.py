#!/usr/bin/env python3
"""
妖股监控主程序 - 整合选股和推送
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_source import TushareDataSource
from strategy import StockStrategy
from pusher import FeishuPusher
from datetime import datetime

# Tushare Token
TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

# 飞书群ID
CHAT_ID = "oc_89478fa81425f2e0d0050ca4744ebb5a"


def run_monitor(push: bool = True) -> list:
    """
    运行妖股监控
    
    Args:
        push: 是否推送到飞书
    
    Returns:
        选股信号列表
    """
    print("=" * 50)
    print(f"🦅 妖股监控启动 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    
    # 初始化组件
    ds = TushareDataSource(TOKEN)
    strategy = StockStrategy(ds)
    pusher = FeishuPusher(CHAT_ID)
    
    # 获取今日日期
    today = ds.get_trade_date(0)
    print(f"\n📅 监控日期: {today}")
    
    # 选股
    print("\n🔍 正在执行选股策略...")
    signals = strategy.select_stocks(today, top_n=10)
    
    print(f"\n✅ 选出 {len(signals)} 只潜力标的:")
    for s in signals:
        print(f"   [{s.strategy}] {s.name}({s.ts_code}) 评分:{s.score}")
    
    # 转换为字典列表
    signal_dicts = [s.to_dict() for s in signals]
    
    # 推送
    if push and signals:
        print("\n📤 准备推送消息...")
        pusher.push_signals(signal_dicts, today)
        print("✅ 消息已格式化完成，等待推送...")
    
    print("\n" + "=" * 50)
    print("监控完成!")
    print("=" * 50)
    
    return signal_dicts


def test_connection():
    """测试Tushare连接"""
    print("测试Tushare连接...")
    ds = TushareDataSource(TOKEN)
    
    today = ds.get_trade_date(0)
    print(f"今日日期: {today}")
    
    # 测试获取涨停数据
    limit_list = ds.get_limit_list(today)
    print(f"✅ 连接成功! 获取到 {len(limit_list)} 条涨停数据")
    
    if limit_list:
        print("\n前3条:")
        for item in limit_list[:3]:
            print(f"  {item.get('ts_code')} {item.get('name')}: {item.get('pct_chg')}%")
    
    return True


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="妖股监控程序")
    parser.add_argument("--test", action="store_true", help="测试连接")
    parser.add_argument("--no-push", action="store_true", help="不推送消息")
    
    args = parser.parse_args()
    
    if args.test:
        test_connection()
    else:
        run_monitor(push=not args.no_push)
