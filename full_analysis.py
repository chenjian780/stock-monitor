#!/usr/bin/env python3
"""
完整的个股分析框架
包含大盘、趋势、板块、交易计划
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from sina_datasource import SinaRealTimeDataSource
from datetime import datetime, timedelta

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

def analyze_stock(ts_code, name):
    """完整分析一只股票"""
    tushare = TushareDataSource(TOKEN)
    sina = SinaRealTimeDataSource()
    
    print("="*70)
    print(f"📊 {name} {ts_code} 完整分析")
    print("="*70)
    print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # 1. 实时价格
    print("\n1️⃣ 实时价格")
    print("-"*70)
    realtime = sina.get_realtime_price(ts_code)
    if realtime:
        print(f"现价: {realtime['price']:.2f}元")
        print(f"涨跌: {realtime['change']:+.2f}元 ({realtime['pct_chg']:+.2f}%)")
        print(f"最高: {realtime['high']:.2f}元")
        print(f"最低: {realtime['low']:.2f}元")
        print(f"开盘: {realtime['open']:.2f}元")
        print(f"昨收: {realtime['pre_close']:.2f}元")
    
    # 2. 近5日走势
    print("\n2️⃣ 近期走势")
    print("-"*70)
    
    today = tushare.get_trade_date(0)
    daily_data = tushare._call_api("daily", params={
        "ts_code": ts_code,
        "start_date": "20260401",
        "end_date": today
    })
    
    if daily_data and len(daily_data) >= 3:
        print(f"近{len(daily_data)}个交易日数据:")
        total_change = 0
        for item in daily_data[-5:]:  # 最近5天
            date = item.get('trade_date', '')
            close = float(item.get('close', 0))
            pct = float(item.get('pct_chg', 0))
            total_change += pct
            print(f"  {date}: {close:.2f}元 ({pct:+.2f}%)")
        
        print(f"\n5日累计涨跌幅: {total_change:+.2f}%")
        
        if total_change > 15:
            trend = "短期涨幅较大，注意回调风险"
        elif total_change > 5:
            trend = "近期强势，趋势向上"
        elif total_change > -5:
            trend = "近期震荡，方向不明"
        else:
            trend = "近期弱势，谨慎观望"
        print(f"趋势判断: {trend}")
    
    # 3. 龙虎榜分析
    print("\n3️⃣ 龙虎榜资金（昨日）")
    print("-"*70)
    
    yesterday = tushare.get_trade_date(-1)
    top_list = tushare.get_top_list(yesterday)
    
    found = False
    for item in top_list:
        if item.get('ts_code') == ts_code:
            found = True
            buy = float(item.get('l_buy', 0))
            sell = float(item.get('l_sell', 0))
            net = buy - sell
            print(f"买入金额: {buy/10000:.0f}万")
            print(f"卖出金额: {sell/10000:.0f}万")
            print(f"净买入: {net/10000:.0f}万")
            if net > 0:
                print("资金动向: 净流入 ✅")
            else:
                print("资金动向: 净流出 ❌")
    
    if not found:
        print("昨日未上龙虎榜")
    
    # 4. 交易计划
    print("\n4️⃣ 交易计划")
    print("-"*70)
    
    if realtime:
        current = realtime['price']
        pre_close = realtime['pre_close']
        
        # 计算建议价位
        buy_zone_low = pre_close * 0.98  # 跌停板附近不考虑，用-2%
        buy_zone_high = pre_close * 1.02  # +2%以内可接受
        stop_loss = current * 0.95  # -5%止损
        take_profit = current * 1.10  # +10%止盈
        
        print(f"【买入区间】{buy_zone_low:.2f}元 - {buy_zone_high:.2f}元")
        print(f"【当前价格】{current:.2f}元")
        
        if buy_zone_low <= current <= buy_zone_high:
            print(f"【判断】当前价格在买入区间内 ✅")
        elif current < buy_zone_low:
            print(f"【判断】价格偏低，可能有机会 💡")
        else:
            print(f"【判断】价格偏高，建议观望 ⏸️")
        
        print(f"\n【止损位】{stop_loss:.2f}元 (-5%)")
        print(f"【止盈位】{take_profit:.2f}元 (+10%)")
        print(f"【持有周期】1-3个交易日")
        print(f"【仓位建议】1手（{current*100:.0f}元），不超过总资金30%")
    
    print("\n" + "="*70)
    print("⚠️ 以上分析仅供参考，不构成投资建议")
    print("="*70)

if __name__ == "__main__":
    # 分析福晶科技
    analyze_stock("002222.SZ", "福晶科技")
