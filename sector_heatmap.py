#!/usr/bin/env python3
"""
实时市场热点 - 基于新浪数据
不依赖AI模型，直接抓实时数据
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from datetime import datetime

def get_sector_heatmap():
    """获取板块热度"""
    ds = TushareDataSource("2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da")
    
    # 获取昨日涨停，分析板块
    yesterday = ds.get_trade_date(-1)
    limit_list = ds.get_limit_list(yesterday)
    
    if not limit_list:
        return None
    
    # 板块分类
    sectors = {
        '航运/港口': [],
        '航空/机场': [],
        '石油/化工': [],
        '银行/金融': [],
        '科技/电子': [],
        '其他': []
    }
    
    for item in limit_list:
        name = item.get('name', '')
        code = item.get('ts_code', '')
        pct = item.get('pct_chg', 0)
        
        if any(k in name for k in ['航', '运', '船', '海', '港']):
            sectors['航运/港口'].append((name, code, pct))
        elif any(k in name for k in ['航', '空', '机']):
            sectors['航空/机场'].append((name, code, pct))
        elif any(k in name for k in ['油', '化', '石']):
            sectors['石油/化工'].append((name, code, pct))
        elif any(k in name for k in ['银', '行', '金', '券']):
            sectors['银行/金融'].append((name, code, pct))
        elif any(k in name for k in ['科', '技', '电', '芯']):
            sectors['科技/电子'].append((name, code, pct))
        else:
            sectors['其他'].append((name, code, pct))
    
    # 排序
    sorted_sectors = sorted(sectors.items(), key=lambda x: len(x[1]), reverse=True)
    
    return {
        'date': yesterday,
        'total': len(limit_list),
        'sectors': sorted_sectors
    }

if __name__ == "__main__":
    print(f"📊 板块热度分析 {datetime.now().strftime('%H:%M')}")
    print("="*60)
    
    result = get_sector_heatmap()
    if result:
        print(f"\n昨日涨停总数: {result['total']}只")
        print(f"日期: {result['date']}")
        print("\n板块分布:")
        
        for sector, stocks in result['sectors'][:5]:
            if stocks:
                print(f"\n{sector}: {len(stocks)}只")
                for name, code, pct in stocks[:3]:
                    print(f"  {name} {code} ({pct}%)")
