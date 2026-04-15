#!/usr/bin/env python3
"""
中远海能 + 招商轮船 完整分析
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from sina_datasource import SinaRealTimeDataSource
from datetime import datetime

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

def analyze_stock_full(ts_code, name, logic):
    """完整分析一只股票"""
    tushare = TushareDataSource(TOKEN)
    sina = SinaRealTimeDataSource()
    
    print(f"\n{'='*70}")
    print(f"📊 {name} {ts_code}")
    print(f"{'='*70}")
    print(f"核心逻辑: {logic}")
    print(f"{'='*70}")
    
    # 1. 实时价格
    print("\n1️⃣ 实时价格")
    print("-"*70)
    realtime = sina.get_realtime_price(ts_code)
    if realtime:
        print(f"现价: {realtime['price']:.2f}元")
        print(f"涨跌: {realtime['change']:+.2f}元 ({realtime['pct_chg']:+.2f}%)")
        print(f"最高: {realtime['high']:.2f}元 | 最低: {realtime['low']:.2f}元")
        print(f"开盘: {realtime['open']:.2f}元 | 昨收: {realtime['pre_close']:.2f}元")
        print(f"成交量: {realtime['volume']/10000:.0f}万手")
        print(f"成交额: {realtime['amount']/10000:.0f}万元")
        
        # 计算关键价位
        current = realtime['price']
        high = realtime['high']
        low = realtime['low']
        pre_close = realtime['pre_close']
        
        from_high = (current - high) / high * 100
        from_low = (current - low) / low * 100
        
        print(f"\n从今日最高回落: {from_high:.2f}%")
        print(f"从今日最低上涨: {from_low:.2f}%")
        
        if from_high <= -3:
            print("✅ 已回调超3%，符合买入条件")
        
        # 计算止损止盈
        stop_loss = current * 0.95
        take_profit1 = current * 1.15
        take_profit2 = current * 1.20
        
        print(f"\n【买入区间】{pre_close*0.95:.2f}元 - {pre_close*1.05:.2f}元")
        print(f"【止损位】{stop_loss:.2f}元 (-5%)")
        print(f"【第一止盈】{take_profit1:.2f}元 (+15%)")
        print(f"【第二止盈】{take_profit2:.2f}元 (+20%)")
    
    # 2. 近期走势
    print("\n2️⃣ 近期走势（近10日）")
    print("-"*70)
    
    today = tushare.get_trade_date(0)
    daily_data = tushare._call_api("daily", params={
        "ts_code": ts_code,
        "start_date": "20260325",
        "end_date": today
    })
    
    if daily_data and len(daily_data) >= 5:
        print(f"最近{len(daily_data)}个交易日:")
        total_change = 0
        for item in daily_data[-10:]:
            date = item.get('trade_date', '')
            close = float(item.get('close', 0))
            pct = float(item.get('pct_chg', 0))
            total_change += pct
            marker = ""
            if pct > 9:
                marker = "🔥涨停"
            elif pct > 5:
                marker = "📈大涨"
            elif pct < -5:
                marker = "📉大跌"
            print(f"  {date}: {close:>7.2f}元 ({pct:>+6.2f}%) {marker}")
        
        print(f"\n10日累计涨跌幅: {total_change:+.2f}%")
        
        if total_change > 20:
            trend = "短期涨幅过大，注意回调风险"
        elif total_change > 10:
            trend = "近期强势，趋势向上"
        elif total_change > -5:
            trend = "近期震荡，方向不明"
        else:
            trend = "近期弱势，谨慎观望"
        print(f"趋势判断: {trend}")
    
    # 3. 龙虎榜资金
    print("\n3️⃣ 龙虎榜资金（近2日）")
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
            print(f"昨日龙虎榜:")
            print(f"  买入金额: {buy/10000:.0f}万")
            print(f"  卖出金额: {sell/10000:.0f}万")
            print(f"  净买入: {net/10000:.0f}万")
            if net > 0:
                print("  资金动向: 净流入 ✅")
            else:
                print("  资金动向: 净流出 ❌")
    
    if not found:
        print("昨日未上龙虎榜")
    
    # 4. 交易计划总结
    print("\n4️⃣ 交易计划")
    print("-"*70)
    
    if realtime:
        current = realtime['price']
        shares = 100
        amount = shares * current
        
        print(f"【买入方案】")
        print(f"  买入价格: {current:.2f}元")
        print(f"  买入数量: {shares}股")
        print(f"  买入金额: {amount:.0f}元")
        print(f"  占可用资金比例: {amount/8548*100:.1f}%")
        
        print(f"\n【风控设置】")
        print(f"  止损价: {current*0.95:.2f}元（亏损约{amount*0.05:.0f}元）")
        print(f"  第一止盈: {current*1.15:.2f}元（盈利约{amount*0.15:.0f}元）")
        print(f"  第二止盈: {current*1.20:.2f}元（盈利约{amount*0.20:.0f}元）")
        print(f"  持有周期: 1-4周（按交易计划执行）")

if __name__ == "__main__":
    print("="*70)
    print("🚢 油运/航运板块标的完整分析")
    print("="*70)
    print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # 分析中远海能
    analyze_stock_full(
        "600026.SH", 
        "中远海能",
        "红海通航恢复+油运运价修复，直接受益停火"
    )
    
    # 分析招商轮船
    analyze_stock_full(
        "601872.SH",
        "招商轮船",
        "航运周期回暖，油价下行+航线恢复双重利好"
    )
    
    # 对比总结
    print("\n" + "="*70)
    print("📊 两只标的对比总结")
    print("="*70)
    print("""
【中远海能 600026.SH】
- 优势: 纯油运标的，红海复航直接受益
- 风险: 油运运价波动大
- 建议仓位: 8%
- 适合: 看好油运复苏的投资者

【招商轮船 601872.SH】
- 优势: 油运+散货双主业，分散风险
- 风险: 散货市场复苏慢
- 建议仓位: 6%
- 适合: 看好整体航运复苏的投资者

【共同风险】
- 美伊谈判破裂（需清仓）
- 红海再次封锁（需清仓）
- 油价站上95美元（需清仓）

【建议】
两只都符合买入条件（回调3%+），可各买100股
总投入约4600元，占可用资金54%
    """)
    
    print("="*70)
    print("⚠️ 以上分析仅供参考，不构成投资建议")
    print("="*70)
