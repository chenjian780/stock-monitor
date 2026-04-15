#!/usr/bin/env python3
"""
市场热点日报 - 基于真实数据
每日自动生成，推送到飞书
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from sina_datasource import SinaRealTimeDataSource
from datetime import datetime

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

def generate_market_report():
    """生成市场热点报告"""
    tushare = TushareDataSource(TOKEN)
    sina = SinaRealTimeDataSource()
    
    lines = [
        "📊 市场热点日报",
        f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "="*60,
        "",
        "🔥 昨日龙虎榜资金流入TOP 10:",
    ]
    
    # 龙虎榜数据
    yesterday = tushare.get_trade_date(-1)
    top_list = tushare.get_top_list(yesterday)
    
    if top_list:
        sorted_list = sorted(top_list, 
                           key=lambda x: float(x.get('l_buy',0))-float(x.get('l_sell',0)), 
                           reverse=True)
        
        for i, item in enumerate(sorted_list[:10], 1):
            name = item.get('name')
            code = item.get('ts_code')
            net = (float(item.get('l_buy',0)) - float(item.get('l_sell',0))) / 10000
            pct = float(item.get('pct_change',0))
            
            # 获取今日实时价格
            realtime = sina.get_realtime_price(code)
            if realtime:
                today_pct = realtime['pct_chg']
                lines.append(f"{i:2d}. {name:8s} {code}: 净买入{net:6.0f}万 昨日{pct:+5.2f}% 今日{today_pct:+5.2f}%")
            else:
                lines.append(f"{i:2d}. {name:8s} {code}: 净买入{net:6.0f}万 昨日{pct:+5.2f}%")
    
    lines.extend([
        "",
        "="*60,
        "💡 解读:",
        "• 以上股票昨日获得大资金关注",
        "• 今日走势可观察资金持续性",
        "• 涨幅3%-7%且趋势良好可考虑跟进",
        "",
        "⚠️ 风险提示: 以上数据仅供参考",
    ])
    
    return "\n".join(lines)

if __name__ == "__main__":
    report = generate_market_report()
    print(report)
    
    # 保存
    with open('/Users/chenjian/.openclaw/workspace/stock_monitor_v2/market_report.txt', 'w') as f:
        f.write(report)
    
    print("\n✅ 报告已保存")
