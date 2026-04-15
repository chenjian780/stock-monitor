#!/usr/bin/env python3
"""
持仓分析 + 执行建议
结合选股结果和当前持仓给出买卖建议
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from datetime import datetime

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

# 当前持仓（基于最新记忆）
HOLDINGS = {
    "000001.SZ": {"name": "平安银行", "shares": 100, "cost": 11.05},
    "601318.SH": {"name": "中国平安", "shares": 100, "cost": 57.531},
}
AVAILABLE_CASH = 8546  # 可用资金约8546元

def get_current_price(ds, ts_code):
    """获取当前价格"""
    try:
        # 使用日线数据获取最新价格
        today = ds.get_trade_date(0)
        yesterday = ds.get_trade_date(-1)
        
        # 先尝试今天数据
        result = ds._call_api("daily", params={"ts_code": ts_code, "trade_date": today})
        if result and len(result) > 0:
            return float(result[0].get("close", 0))
        
        # 没有今天数据就用昨天
        result = ds._call_api("daily", params={"ts_code": ts_code, "trade_date": yesterday})
        if result and len(result) > 0:
            return float(result[0].get("close", 0))
        
        return None
    except Exception as e:
        print(f"获取价格失败 {ts_code}: {e}")
        return None

def analyze_holdings():
    """分析持仓并给出建议"""
    ds = TushareDataSource(TOKEN)
    
    print("="*70)
    print("📊 持仓分析 + 执行建议")
    print("="*70)
    print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # 分析现有持仓
    print("\n💼 当前持仓分析:")
    print("-"*70)
    
    total_market_value = 0
    total_cost = 0
    
    for ts_code, info in HOLDINGS.items():
        current_price = get_current_price(ds, ts_code)
        if current_price:
            market_value = info["shares"] * current_price
            cost_value = info["shares"] * info["cost"]
            profit = market_value - cost_value
            profit_pct = (profit / cost_value) * 100
            
            total_market_value += market_value
            total_cost += cost_value
            
            # 判断状态
            if profit_pct >= 10:
                status = "🎯 可考虑止盈"
            elif profit_pct <= -15:
                status = "🚨 触发止损，建议卖出"
            elif profit_pct <= -7:
                status = "⚠️ 接近止损，密切关注"
            else:
                status = "✅ 正常持有"
            
            print(f"\n{info['name']} ({ts_code})")
            print(f"  持股: {info['shares']}股 | 成本: {info['cost']:.2f}元")
            print(f"  现价: {current_price:.2f}元 | 市值: {market_value:.0f}元")
            print(f"  盈亏: {profit:+.2f}元 ({profit_pct:+.2f}%)")
            print(f"  建议: {status}")
    
    total_profit = total_market_value - total_cost
    total_profit_pct = (total_profit / total_cost) * 100 if total_cost > 0 else 0
    
    print(f"\n{'-'*70}")
    print(f"持仓总市值: {total_market_value:.0f}元")
    print(f"持仓总成本: {total_cost:.0f}元")
    print(f"持仓总盈亏: {total_profit:+.2f}元 ({total_profit_pct:+.2f}%)")
    print(f"可用资金: {AVAILABLE_CASH}元")
    print(f"总资产: {total_market_value + AVAILABLE_CASH:.0f}元")
    
    # 买入建议
    print("\n" + "="*70)
    print("🎯 买入建议:")
    print("="*70)
    
    # 基于今日龙虎榜数据
    yesterday = ds.get_trade_date(-1)
    top_list = ds.get_top_list(yesterday)
    
    if top_list:
        # 按净买入排序
        sorted_list = sorted(top_list, 
                           key=lambda x: float(x.get('l_buy', 0)) - float(x.get('l_sell', 0)), 
                           reverse=True)
        
        print(f"\n基于昨日龙虎榜，今日可关注（按资金流入排序）:")
        print("-"*70)
        
        for i, item in enumerate(sorted_list[:5], 1):
            name = item.get('name')
            code = item.get('ts_code')
            buy = float(item.get('l_buy', 0))
            sell = float(item.get('l_sell', 0))
            net = buy - sell
            close = float(item.get('close', 0))
            pct = float(item.get('pct_change', 0))
            
            # 计算可买股数（假设买1000元）
            buy_amount = 1000
            shares = int(buy_amount / close / 100) * 100  # 取整手
            if shares < 100:
                shares = 100
            actual_amount = shares * close
            
            print(f"\n{i}. {name} ({code})")
            print(f"   昨日净买入: {net/10000:.0f}万 | 涨幅: {pct:.2f}%")
            print(f"   现价: {close:.2f}元")
            print(f"   💡 建议: 可买入 {shares}股，约{actual_amount:.0f}元")
            print(f"   策略: 龙虎榜资金介入，观察今日持续性")
    
    # 综合建议
    print("\n" + "="*70)
    print("📋 今日执行清单:")
    print("="*70)
    
    print("\n【持仓操作】")
    print("  □ 检查平安银行和中国平安是否触发止损(-15%)")
    print("  □ 观察大盘情绪，决定是否继续持有")
    
    print("\n【买入操作】")
    print(f"  □ 可用资金: {AVAILABLE_CASH}元，建议分批使用")
    print("  □ 优先关注龙虎榜资金流入前3名")
    print("  □ 单票投入不超过2000元，分散风险")
    
    print("\n【盯盘重点】")
    print("  □ 9:30-10:00 观察昨日涨停股开盘情况")
    print("  □ 10:00-10:30 寻找首板机会")
    print("  □ 14:30-15:00 观察尾盘资金动向")
    
    print("\n" + "="*70)
    print("⚠️  风险提示: 以上建议基于历史数据，不构成投资建议")
    print("    请结合实时行情、大盘情绪、个人风险承受能力决策")
    print("="*70)

if __name__ == "__main__":
    analyze_holdings()
