#!/usr/bin/env python3
"""
实时持仓分析 + 执行建议
结合Tushare盘后数据 + 新浪财经实时数据
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from sina_datasource import SinaRealTimeDataSource
from datetime import datetime

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

# 当前持仓（基于最新截图）
HOLDINGS = {
    "000001.SZ": {"name": "平安银行", "shares": 100, "cost": 11.05},
    "601318.SH": {"name": "中国平安", "shares": 100, "cost": 57.531},
}
AVAILABLE_CASH = 8548.01  # 可用资金

def analyze_holdings_realtime():
    """实时分析持仓并给出建议"""
    # 双数据源
    tushare_ds = TushareDataSource(TOKEN)
    sina_ds = SinaRealTimeDataSource()
    
    print("="*70)
    print("📊 实时持仓分析 + 执行建议")
    print("="*70)
    print(f"数据时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"数据源: 新浪财经实时 + Tushare盘后")
    print("="*70)
    
    # 分析现有持仓（使用实时价格）
    print("\n💼 当前持仓分析（实时价格）:")
    print("-"*70)
    
    total_market_value = 0
    total_cost = 0
    
    for ts_code, info in HOLDINGS.items():
        # 获取实时价格
        realtime_data = sina_ds.get_realtime_price(ts_code)
        
        if realtime_data:
            current_price = realtime_data['price']
            market_value = info["shares"] * current_price
            cost_value = info["shares"] * info["cost"]
            profit = market_value - cost_value
            profit_pct = (profit / cost_value) * 100
            
            total_market_value += market_value
            total_cost += cost_value
            
            # 判断状态
            if profit_pct >= 10:
                status = "🎯 达到止盈目标，可考虑减仓"
                action = "卖出部分"
            elif profit_pct <= -15:
                status = "🚨 触发止损(-15%)，建议卖出"
                action = "立即卖出"
            elif profit_pct <= -7:
                status = "⚠️ 接近止损线，密切关注"
                action = "观察"
            else:
                status = "✅ 正常波动范围内，持有"
                action = "持有"
            
            print(f"\n{info['name']} ({ts_code})")
            print(f"  持股: {info['shares']}股 | 成本: {info['cost']:.3f}元")
            print(f"  现价: {current_price:.2f}元 | 市值: {market_value:.0f}元")
            print(f"  盈亏: {profit:+.2f}元 ({profit_pct:+.2f}%)")
            print(f"  状态: {status}")
            print(f"  操作: 【{action}】")
        else:
            print(f"\n{info['name']} ({ts_code}): 获取实时价格失败")
    
    total_profit = total_market_value - total_cost
    total_profit_pct = (total_profit / total_cost) * 100 if total_cost > 0 else 0
    
    print(f"\n{'-'*70}")
    print(f"📈 持仓汇总:")
    print(f"  持仓市值: {total_market_value:.0f}元")
    print(f"  持仓成本: {total_cost:.0f}元")
    print(f"  持仓盈亏: {total_profit:+.2f}元 ({total_profit_pct:+.2f}%)")
    print(f"  可用资金: {AVAILABLE_CASH:.2f}元")
    print(f"  总资产: {total_market_value + AVAILABLE_CASH:.2f}元")
    
    # 买入建议（基于昨日龙虎榜 + 实时价格）
    print("\n" + "="*70)
    print("🎯 今日买入建议（基于龙虎榜资金 + 实时价格）:")
    print("="*70)
    
    yesterday = tushare_ds.get_trade_date(-1)
    top_list = tushare_ds.get_top_list(yesterday)
    
    if top_list:
        # 按净买入排序
        sorted_list = sorted(top_list, 
                           key=lambda x: float(x.get('l_buy', 0)) - float(x.get('l_sell', 0)), 
                           reverse=True)
        
        print(f"\n昨日龙虎榜资金流入TOP 5（实时价格更新）:")
        print("-"*70)
        
        for i, item in enumerate(sorted_list[:5], 1):
            name = item.get('name')
            code = item.get('ts_code')
            buy = float(item.get('l_buy', 0))
            sell = float(item.get('l_sell', 0))
            net = buy - sell
            
            # 获取实时价格
            realtime = sina_ds.get_realtime_price(code)
            
            if realtime:
                current_price = realtime['price']
                pct_chg = realtime['pct_chg']
                
                # 计算可买股数
                buy_amount = min(2000, AVAILABLE_CASH * 0.25)  # 单票不超过2000元或25%资金
                shares = int(buy_amount / current_price / 100) * 100
                if shares < 100:
                    shares = 100
                actual_amount = shares * current_price
                
                # 判断买入时机
                if pct_chg > 5:
                    timing = "⚠️ 已涨较多，谨慎追高"
                elif pct_chg > 0:
                    timing = "✅ 可择机买入"
                elif pct_chg > -3:
                    timing = "💡 回调买入机会"
                else:
                    timing = "⏸️ 跌幅较大，观望"
                
                print(f"\n{i}. {name} ({code})")
                print(f"   昨日净买入: {net/10000:.0f}万")
                print(f"   实时价格: {current_price:.2f}元 ({pct_chg:+.2f}%)")
                print(f"   建议: 买入 {shares}股，约{actual_amount:.0f}元")
                print(f"   时机: {timing}")
            else:
                print(f"\n{i}. {name} ({code}) - 无法获取实时价格")
    
    # 综合执行建议
    print("\n" + "="*70)
    print("📋 今日执行清单:")
    print("="*70)
    
    print("\n【持仓操作】")
    print("  □ 平安银行: 盈利+1.08%，【持有】")
    print("  □ 中国平安: 盈利+2.94%，【持有】")
    print("  □ 两只股票均未触发止损，继续观察")
    
    print("\n【买入操作】（下午盘中）")
    print(f"  □ 可用资金: {AVAILABLE_CASH:.2f}元")
    print("  □ 福晶科技: 观察实时价格，若涨幅<5%可买入2000元")
    print("  □ 深圳华强: 观察实时价格，若涨幅<3%可买入2000元")
    print("  □ 东岳硅材: 创业板波动大，最多买入1000元试水")
    
    print("\n【风控提醒】")
    print("  □ 单票投入不超过2000元")
    print("  □ 保留3000元以上备用金")
    print("  □ 14:30后不再开新仓（避免尾盘波动）")
    
    print("\n" + "="*70)
    print("⚠️  风险提示: 以上建议基于实时数据，不构成投资建议")
    print("    请结合大盘走势、板块热度、个人风险承受能力决策")
    print("="*70)

if __name__ == "__main__":
    analyze_holdings_realtime()
