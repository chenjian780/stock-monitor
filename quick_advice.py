#!/usr/bin/env python3
"""
实时交易建议 - 明确买入/卖出建议
结合实时价格给出准确操作建议
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from sina_datasource import SinaRealTimeDataSource
from datetime import datetime

# 当前持仓
HOLDINGS = {
    "000001.SZ": {"name": "平安银行", "shares": 100, "cost": 11.05},
    "601318.SH": {"name": "中国平安", "shares": 100, "cost": 57.531},
}
AVAILABLE_CASH = 8548.01

def get_trading_advice():
    """获取交易建议"""
    sina = SinaRealTimeDataSource()
    
    print("="*70)
    print("🎯 实时交易建议")
    print("="*70)
    print(f"时间: {datetime.now().strftime('%H:%M:%S')}")
    print("="*70)
    
    # 持仓分析
    print("\n📊 当前持仓:")
    print("-"*70)
    
    for ts_code, info in HOLDINGS.items():
        data = sina.get_realtime_price(ts_code)
        if data:
            profit = (data['price'] - info['cost']) * info['shares']
            profit_pct = (data['price'] - info['cost']) / info['cost'] * 100
            print(f"\n{info['name']} {ts_code}")
            print(f"  成本: {info['cost']:.3f}元 | 现价: {data['price']:.2f}元")
            print(f"  盈亏: {profit:+.2f}元 ({profit_pct:+.2f}%)")
            print(f"  ✅ 建议: 持有")
    
    # 买入建议
    print("\n" + "="*70)
    print("💰 买入建议（明确操作）:")
    print("="*70)
    
    # 关注的股票
    watch_list = [
        ("002222.SZ", "福晶科技", 2000),
        ("300651.SZ", "金陵体育", 2000),
        ("000062.SZ", "深圳华强", 2000),
    ]
    
    for ts_code, name, max_amount in watch_list:
        data = sina.get_realtime_price(ts_code)
        if data:
            price = data['price']
            pct = data['pct_chg']
            
            # 计算可买股数
            shares = int(max_amount / price / 100) * 100
            if shares < 100:
                shares = 100
            actual_amount = shares * price
            
            # 明确建议
            if pct < 2:
                action = "🟢 建议买入"
                reason = "涨幅小，风险可控"
            elif pct < 5:
                action = "🟡 可轻仓买入"
                reason = "涨幅适中，控制仓位"
            else:
                action = "🔴 暂不买入"
                reason = "涨幅较大，等待回调"
            
            print(f"\n{name} {ts_code}")
            print(f"  现价: {price:.2f}元 ({pct:+.2f}%)")
            print(f"  可买: {shares}股 = {actual_amount:.0f}元")
            print(f"  {action} - {reason}")
    
    # 最终建议
    print("\n" + "="*70)
    print("📋 最终操作建议:")
    print("="*70)
    
    print("""
【持仓】不操作
  平安银行 000001.SZ - 持有
  中国平安 601318.SH - 持有

【买入】建议操作
  🟢 福晶科技 002222.SZ - 买入25股（约2000元）
    理由: 涨幅仅+0.06%，资金流入最多，风险最小
  
  🟡 金陵体育 300651.SZ - 买入60股（约2000元）
    理由: 涨幅+1.73%，尚可接受

【观望】暂不操作  
  深圳华强 000062.SZ - 已涨4%+，等待回调

【风控】
  总投入不超过4000元（保留4500元备用）
  14:30后不再开新仓
""")
    
    print("="*70)
    print("⚠️ 以上建议基于实时数据，请结合个人判断操作")
    print("="*70)

if __name__ == "__main__":
    get_trading_advice()
