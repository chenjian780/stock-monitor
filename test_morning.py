#!/usr/bin/env python3
"""
模拟早盘9:00选股测试
使用昨日数据模拟开盘场景
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from strategy import StockStrategy
from datetime import datetime, timedelta

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

def simulate_morning_scan():
    """模拟早盘选股"""
    print("="*60)
    print("🌅 模拟早盘9:00选股测试")
    print("="*60)
    print(f"假设时间: 2026-04-08 09:00")
    print(f"使用数据: 昨日(2026-04-07)收盘数据作为参考")
    print("="*60)
    
    ds = TushareDataSource(TOKEN)
    strategy = StockStrategy(ds)
    
    # 获取昨天数据作为"昨日涨停"参考
    yesterday = "20260407"
    
    print("\n📊 昨日涨停回顾（预判今日机会）:")
    print("-"*60)
    
    # 获取昨日涨停列表
    limit_list = ds.get_limit_list(yesterday)
    print(f"昨日涨停股票: {len(limit_list)} 只")
    
    if limit_list:
        print("\n昨日首板股票（今日可能1进2）:")
        first_limits = [s for s in limit_list if str(s.get('limit_times', 0)) == '1']
        for item in first_limits[:5]:
            print(f"  🔥 {item.get('name')} ({item.get('ts_code')}) - 首板")
        if len(first_limits) > 5:
            print(f"  ... 还有 {len(first_limits)-5} 只")
    
    # 获取龙虎榜数据
    print("\n📈 昨日龙虎榜（机构/游资介入）:")
    top_list = ds.get_top_list(yesterday)
    if top_list:
        # 按净买入排序
        sorted_list = sorted(top_list, 
                           key=lambda x: float(x.get('l_buy', 0)) - float(x.get('l_sell', 0)), 
                           reverse=True)
        for item in sorted_list[:5]:
            name = item.get('name')
            code = item.get('ts_code')
            buy = float(item.get('l_buy', 0))
            sell = float(item.get('l_sell', 0))
            net = buy - sell
            print(f"  🐉 {name} ({code}) - 净买入 {net/10000:.0f}万")
    
    # 执行选股策略
    print("\n" + "="*60)
    print("🎯 综合选股结果（基于昨日数据）:")
    print("="*60)
    
    signals = strategy.select_stocks(yesterday, top_n=10)
    
    if signals:
        for i, s in enumerate(signals, 1):
            emoji = {"first_limit": "🔥", "continuous_limit": "🚀", "dragon_tiger": "🐉"}.get(s.strategy, "⭐")
            print(f"\n{i}. {emoji} {s.name} ({s.ts_code})")
            print(f"   策略: {s.strategy} | 评分: {s.score}/100")
            print(f"   理由: {'; '.join(s.reason)}")
            
            # 早盘操作建议
            if s.strategy == "first_limit":
                print(f"   💡 建议: 关注开盘情况，若高开3%以内可考虑跟进")
            elif s.strategy == "continuous_limit":
                print(f"   💡 建议: 连板股风险较高，谨慎追高")
            elif s.strategy == "dragon_tiger":
                print(f"   💡 建议: 有资金介入，观察今日持续性")
    else:
        print("\n暂无符合条件的标的")
    
    print("\n" + "="*60)
    print("⚠️  提示: 以上为基于昨日数据的预判，实际开盘请结合")
    print("    集合竞价、板块热度、大盘情绪综合判断")
    print("="*60)

if __name__ == "__main__":
    simulate_morning_scan()
