#!/usr/bin/env python3
"""
一季报预增筛选模块
结合业绩+技术+资金，选出优质标的
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from sina_datasource import SinaRealTimeDataSource
from datetime import datetime

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

# 一季报预增股票池（基于豆包清单+市场数据）
Q1_GROWTH_STOCKS = {
    # AI算力/光模块
    "300308.SZ": {"name": "中际旭创", "sector": "光模块", "growth": "60%-80%", "pe": 35},
    "300394.SZ": {"name": "天孚通信", "sector": "光器件", "growth": "55%-75%", "pe": 38},
    "300502.SZ": {"name": "新易盛", "sector": "光模块", "growth": "70%-90%", "pe": 32},
    
    # 半导体
    "688008.SH": {"name": "澜起科技", "sector": "半导体", "growth": "40%-60%", "pe": 40},
    "300223.SZ": {"name": "北京君正", "sector": "车载芯片", "growth": "50%-70%", "pe": 36},
    "603986.SH": {"name": "兆易创新", "sector": "存储芯片", "growth": "35%-55%", "pe": 39},
    
    # 光伏/储能
    "601012.SH": {"name": "隆基绿能", "sector": "光伏", "growth": "25%-45%", "pe": 18},
    "300274.SZ": {"name": "阳光电源", "sector": "储能", "growth": "45%-65%", "pe": 28},
    "300763.SZ": {"name": "锦浪科技", "sector": "逆变器", "growth": "60%-80%", "pe": 30},
    
    # 创新药/CXO
    "603259.SH": {"name": "药明康德", "sector": "CXO", "growth": "20%-40%", "pe": 25},
    "600276.SH": {"name": "恒瑞医药", "sector": "创新药", "growth": "30%-50%", "pe": 32},
    "300347.SZ": {"name": "泰格医药", "sector": "CRO", "growth": "25%-45%", "pe": 27},
    
    # 红利低波
    "600900.SH": {"name": "长江电力", "sector": "水电", "growth": "10%-20%", "pe": 16, "dividend": ">4%"},
    "601088.SH": {"name": "中国神华", "sector": "煤炭", "growth": "15%-25%", "pe": 10, "dividend": ">5%"},
    "601398.SH": {"name": "工商银行", "sector": "银行", "growth": "5%-10%", "pe": 5, "dividend": ">4.5%"},
}

def check_q1_growth(ts_code):
    """检查是否在一季报预增列表"""
    return Q1_GROWTH_STOCKS.get(ts_code)

def analyze_with_fundamental(ts_code, name):
    """结合基本面+技术分析"""
    sina = SinaRealTimeDataSource()
    
    # 获取实时价格
    realtime = sina.get_realtime_price(ts_code)
    if not realtime:
        return None
    
    # 基本面数据
    fundamental = check_q1_growth(ts_code)
    
    result = {
        'name': name,
        'code': ts_code,
        'price': realtime['price'],
        'pct_chg': realtime['pct_chg'],
        'fundamental': fundamental
    }
    
    # 如果有基本面数据，加分
    if fundamental:
        result['has_q1_growth'] = True
        result['growth'] = fundamental.get('growth')
        result['pe'] = fundamental.get('pe')
        result['sector'] = fundamental.get('sector')
    else:
        result['has_q1_growth'] = False
    
    return result

if __name__ == "__main__":
    print("📊 一季报预增股票池")
    print(f"时间: {datetime.now().strftime('%H:%M')}")
    print("="*60)
    
    for code, info in Q1_GROWTH_STOCKS.items():
        print(f"\n{info['name']} {code}")
        print(f"  板块: {info['sector']}")
        print(f"  预增: {info['growth']}")
        print(f"  PE: {info['pe']}倍")
        if 'dividend' in info:
            print(f"  股息率: {info['dividend']}")
    
    print(f"\n{'='*60}")
    print(f"共 {len(Q1_GROWTH_STOCKS)} 只")
    print("明日选股时优先关注这些标的")
