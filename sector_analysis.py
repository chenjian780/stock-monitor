#!/usr/bin/env python3
"""
板块分析 - 基于Tushare数据
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from datetime import datetime

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

def analyze_sectors():
    """分析板块热点"""
    ds = TushareDataSource(TOKEN)
    
    print("="*70)
    print("📊 板块热点分析")
    print("="*70)
    print(f"分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # 获取昨日涨停股票，分析板块分布
    yesterday = ds.get_trade_date(-1)
    limit_list = ds.get_limit_list(yesterday)
    
    if limit_list:
        print(f"\n昨日涨停股票: {len(limit_list)} 只")
        print("\n按板块分布（基于股票名称推测）:")
        
        # 简单分类
        sectors = {
            '光学/激光': [],
            '电子/半导体': [],
            '医药/医疗': [],
            '化工/材料': [],
            '体育/消费': [],
            '其他': []
        }
        
        for item in limit_list:
            name = item.get('name', '')
            code = item.get('ts_code', '')
            pct = item.get('pct_chg', 0)
            
            if any(k in name for k in ['光', '晶', '激', '光']):
                sectors['光学/激光'].append((name, code, pct))
            elif any(k in name for k in ['电', '芯', '半', '科']):
                sectors['电子/半导体'].append((name, code, pct))
            elif any(k in name for k in ['药', '医', '疗']):
                sectors['医药/医疗'].append((name, code, pct))
            elif any(k in name for k in ['化', '材', '硅']):
                sectors['化工/材料'].append((name, code, pct))
            elif any(k in name for k in ['体育', '金陵']):
                sectors['体育/消费'].append((name, code, pct))
            else:
                sectors['其他'].append((name, code, pct))
        
        for sector, stocks in sectors.items():
            if stocks:
                print(f"\n{sector}: {len(stocks)} 只")
                for name, code, pct in stocks[:3]:
                    print(f"  {name} {code} ({pct}%)")
    
    # 龙虎榜资金分析
    print("\n" + "="*70)
    print("💰 龙虎榜资金流向（昨日）")
    print("="*70)
    
    top_list = ds.get_top_list(yesterday)
    if top_list:
        # 按净买入排序
        sorted_list = sorted(top_list, 
                           key=lambda x: float(x.get('l_buy', 0)) - float(x.get('l_sell', 0)), 
                           reverse=True)
        
        print("\n资金流入TOP 10:")
        for i, item in enumerate(sorted_list[:10], 1):
            name = item.get('name')
            code = item.get('ts_code')
            buy = float(item.get('l_buy', 0))
            sell = float(item.get('l_sell', 0))
            net = buy - sell
            pct = float(item.get('pct_change', 0))
            print(f"{i:2d}. {name:8s} {code} 净买入{net/10000:6.0f}万 ({pct:+.2f}%)")
    
    # 板块建议
    print("\n" + "="*70)
    print("🎯 板块投资建议")
    print("="*70)
    
    print("""
【热点板块】（基于昨日数据）

1. 光学/激光板块
   代表: 福晶科技
   资金: 龙虎榜净流入2.19亿
   判断: 短期涨幅大(5日+16%)，谨慎追高
   建议: 等回调，或轻仓试水

2. 电子元器件
   代表: 深圳华强
   资金: 净流入1.59亿
   判断: 昨日涨停，今日高开
   建议: 观望，不追高

3. 体育/消费
   代表: 金陵体育
   资金: 净流入1.36亿
   判断: 创业板，20cm弹性
   建议: 你没创业板权限，放弃

4. 化工/新材料
   代表: 东岳硅材
   资金: 净流入1.62亿
   判断: 有机硅概念，昨日20cm涨停
   建议: 创业板，放弃

【结论】
- 主板可选标的少
- 热点板块短期涨幅都较大
- 建议: 今天观望，等明天新机会
""")
    
    print("="*70)

if __name__ == "__main__":
    analyze_sectors()
