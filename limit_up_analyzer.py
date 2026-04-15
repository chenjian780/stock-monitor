#!/usr/bin/env python3
"""
涨停股智能分析 - 整合Tavily搜索和实时数据
发现涨停→搜索原因→分析题材→给出建议
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from sina_datasource import SinaRealTimeDataSource
from tavily_search import search, format_results
from datetime import datetime

# 今日跟踪的涨停股
TODAY_LIMIT_UP = [
    {"code": "600743.SH", "name": "华远控股", "boards": 5, "price": 2.92},
    {"code": "002364.SZ", "name": "中恒电气", "boards": 3, "price": 38.63},
    {"code": "002297.SZ", "name": "博云新材", "boards": 1, "price": 12.08},
    {"code": "002439.SZ", "name": "启明星辰", "boards": 1, "price": 14.26},
    {"code": "000791.SZ", "name": "甘肃能源", "boards": 1, "price": 8.00},
    {"code": "000612.SZ", "name": "焦作万方", "boards": 1, "price": 13.51},
]

def analyze_limit_up_stock(stock):
    """分析单只涨停股"""
    print(f"\n{'='*60}")
    print(f"🔥 分析: {stock['name']} ({stock['code']}) {stock['boards']}连板")
    print(f"{'='*60}")
    
    # 1. 搜索涨停原因
    query = f"{stock['name']} {stock['code'].split('.')[0]} 涨停原因 题材"
    print(f"\n📰 搜索: {query}")
    
    search_result = search(query, max_results=3)
    if search_result:
        print("\n🔍 搜索结果:")
        for i, result in enumerate(search_result.get('results', [])[:3], 1):
            title = result.get('title', '')
            content = result.get('content', '')[:150]
            print(f"\n{i}. {title}")
            print(f"   {content}...")
    
    # 2. 给出建议
    print(f"\n💡 操作建议:")
    if stock['boards'] >= 5:
        print(f"   ❌ 不建议追入 - 已{stock['boards']}连板，位置太高，风险大于机会")
        print(f"   📌 可等回调后二波机会")
    elif stock['boards'] >= 3:
        print(f"   ⚠️ 谨慎 - {stock['boards']}连板，仅适合激进选手小仓位试错")
        print(f"   📌 明天若开板换手充分可考虑")
    else:
        print(f"   ✅ 关注 - 首板涨停，若明天2连板且封单坚决可考虑追入")
        print(f"   📌 今晚复盘看龙虎榜，机构买入则加分")
    
    return True

def run_analysis():
    """运行完整分析"""
    print("="*60)
    print(f"🦅 涨停股智能分析 - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("="*60)
    
    for stock in TODAY_LIMIT_UP:
        analyze_limit_up_stock(stock)
    
    print(f"\n{'='*60}")
    print("📋 总结:")
    print("   • 华远控股(5板)、中恒电气(3板): 位置高，不追")
    print("   • 4只首板股: 关注明天能否2连板")
    print("   • 今晚看龙虎榜，明天9:25竞价再决策")
    print("="*60)

if __name__ == "__main__":
    run_analysis()
