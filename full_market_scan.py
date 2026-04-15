#!/usr/bin/env python3
"""
全市场妖股扫描 - 使用Tushare daily接口
每天10:00运行，扫描5000+只股票
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

import requests
import re
from datetime import datetime
from data_source import TushareDataSource

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

def get_stock_name(ts_code):
    """获取股票名称"""
    c, ex = ts_code.split('.')
    sina_code = f"sz{c}" if ex == 'SZ' else f"sh{c}"
    url = f"https://hq.sinajs.cn/list={sina_code}"
    headers = {
        'Referer': 'https://finance.sina.com.cn',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    try:
        r = requests.get(url, headers=headers, timeout=2)
        r.encoding = 'gb2312'
        match = re.search(r'var hq_str_\w+="([^,]*),', r.text)
        return match.group(1) if match else ts_code
    except:
        return ts_code

def scan_market():
    """扫描全市场"""
    print("🔥 全市场妖股扫描 - Tushare Pro")
    print("="*70)
    print(f"时间: {datetime.now().strftime('%H:%M:%S')}")
    print("="*70)
    
    ds = TushareDataSource(TOKEN)
    
    # 获取今日数据
    print("\n获取今日日线数据...")
    daily_data = ds.get_daily("20260410")
    
    if not daily_data or len(daily_data) == 0:
        print("今日数据尚未更新，尝试获取昨日数据对比...")
        daily_data = ds.get_daily("20260409")
        if not daily_data:
            print("获取数据失败")
            return
    
    print(f"获取到 {len(daily_data)} 只股票数据")
    
    # 筛选强势股
    limit_up = []      # 涨停 >=9.5%
    strong = []        # 强势 5-9.5%
    good = []          # 良好 3-5%
    
    for stock in daily_data:
        pct_chg = stock.get('pct_chg')
        if pct_chg is None:
            continue
        
        if pct_chg >= 9.5:
            limit_up.append(stock)
        elif pct_chg >= 5:
            strong.append(stock)
        elif pct_chg >= 3:
            good.append(stock)
    
    # 排序
    limit_up.sort(key=lambda x: x.get('pct_chg', 0), reverse=True)
    strong.sort(key=lambda x: x.get('pct_chg', 0), reverse=True)
    good.sort(key=lambda x: x.get('pct_chg', 0), reverse=True)
    
    print(f"\n📊 扫描结果（{len(daily_data)}只）:")
    print(f"   涨停股 (>=9.5%): {len(limit_up)} 只")
    print(f"   强势股 (5-9.5%): {len(strong)} 只")
    print(f"   良好股 (3-5%): {len(good)} 只")
    
    # 显示结果
    print("\n" + "="*70)
    print(f"🔥 涨停股 TOP 20 ({len(limit_up)}只):")
    print("-"*70)
    if limit_up:
        for i, s in enumerate(limit_up[:20], 1):
            name = get_stock_name(s['ts_code'])
            amount = s.get('amount', 0) / 10000  # 万元
            print(f"{i:2}. 🚀 {name} ({s['ts_code']}): {s['close']:.2f}元 ({s['pct_chg']:+.2f}%) 成交:{amount:.0f}万")
    else:
        print("   暂无涨停股")
    
    print("\n" + "="*70)
    print(f"📈 强势股 TOP 20 ({len(strong)}只):")
    print("-"*70)
    for i, s in enumerate(strong[:20], 1):
        name = get_stock_name(s['ts_code'])
        amount = s.get('amount', 0) / 10000
        print(f"{i:2}. 📈 {name} ({s['ts_code']}): {s['close']:.2f}元 ({s['pct_chg']:+.2f}%) 成交:{amount:.0f}万")
    
    print("\n" + "="*70)
    print(f"🟢 良好股 TOP 20 ({len(good)}只):")
    print("-"*70)
    for i, s in enumerate(good[:20], 1):
        name = get_stock_name(s['ts_code'])
        amount = s.get('amount', 0) / 10000
        print(f"{i:2}. 🟢 {name} ({s['ts_code']}): {s['close']:.2f}元 ({s['pct_chg']:+.2f}%) 成交:{amount:.0f}万")
    
    # 选股建议
    print("\n" + "="*70)
    print("💡 选股建议:")
    print("-"*70)
    
    if limit_up:
        print(f"✅ 发现 {len(limit_up)} 只涨停股，建议关注连板潜力:")
        for s in limit_up[:5]:
            name = get_stock_name(s['ts_code'])
            print(f"   • {name} ({s['ts_code']})")
    elif strong:
        print(f"✅ 发现 {len(strong)} 只强势股，建议关注:")
        for s in strong[:5]:
            name = get_stock_name(s['ts_code'])
            print(f"   • {name} ({s['ts_code']})")
    else:
        print("⚠️ 今日市场偏温和，暂无明确妖股标的")
        print("   建议关注板块轮动机会")
    
    print("\n" + "="*70)
    print("✅ 扫描完成!")
    print("="*70)

if __name__ == "__main__":
    scan_market()
