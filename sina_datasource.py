#!/usr/bin/env python3
"""
新浪财经实时数据源
提供盘中实时价格
"""
import requests
import json
import re
from typing import Dict, Optional
from datetime import datetime

class SinaRealTimeDataSource:
    """新浪财经实时数据源"""
    
    def __init__(self):
        self.base_url = "https://hq.sinajs.cn"
        
    def _get_sina_code(self, ts_code: str) -> str:
        """转换Tushare代码为新浪代码"""
        # 000001.SZ -> sz000001
        # 600000.SH -> sh600000
        code, exchange = ts_code.split('.')
        if exchange == 'SZ':
            return f"sz{code}"
        elif exchange == 'SH':
            return f"sh{code}"
        return ts_code.lower()
    
    def get_realtime_price(self, ts_code: str) -> Optional[Dict]:
        """获取实时价格"""
        try:
            sina_code = self._get_sina_code(ts_code)
            url = f"{self.base_url}/list={sina_code}"
            
            headers = {
                'Referer': 'https://finance.sina.com.cn',
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = 'gb2312'
            
            # 解析返回数据
            # var hq_str_sz000001="平安银行,11.15,11.10,11.15,11.18,11.08,11.14,11.15,1234567,13723456.78,...";
            match = re.search(r'var hq_str_\w+="([^"]*)"', response.text)
            if not match:
                return None
                
            data_str = match.group(1)
            if not data_str or data_str == '':
                return None
                
            fields = data_str.split(',')
            if len(fields) < 33:
                return None
            
            # 字段说明（以平安银行为例）
            # 0: 股票名称
            # 1: 今日开盘价
            # 2: 昨日收盘价
            # 3: 当前价格
            # 4: 今日最高价
            # 5: 今日最低价
            # 6-7: 买一价、卖一价
            # 8: 成交量（股）
            # 9: 成交额（元）
            # 10-17: 买一到买五报价和数量
            # 18-27: 卖一到卖五报价和数量
            # 28: 日期
            # 29: 时间
            
            return {
                'name': fields[0],
                'open': float(fields[1]),
                'pre_close': float(fields[2]),
                'price': float(fields[3]),
                'high': float(fields[4]),
                'low': float(fields[5]),
                'volume': int(fields[8]),
                'amount': float(fields[9]),
                'date': fields[30] if len(fields) > 30 else '',
                'time': fields[31] if len(fields) > 31 else '',
                'change': float(fields[3]) - float(fields[2]),
                'pct_chg': (float(fields[3]) - float(fields[2])) / float(fields[2]) * 100
            }
            
        except Exception as e:
            print(f"获取实时价格失败 {ts_code}: {e}")
            return None
    
    def get_batch_realtime(self, ts_codes: list) -> Dict[str, Dict]:
        """批量获取实时价格"""
        results = {}
        for code in ts_codes:
            data = self.get_realtime_price(code)
            if data:
                results[code] = data
        return results


if __name__ == "__main__":
    # 测试
    ds = SinaRealTimeDataSource()
    
    # 测试持仓股票
    test_codes = ["000001.SZ", "601318.SH"]
    
    print("新浪财经实时数据测试")
    print("="*60)
    
    for code in test_codes:
        data = ds.get_realtime_price(code)
        if data:
            print(f"\n{data['name']} ({code})")
            print(f"  现价: {data['price']:.2f}")
            print(f"  涨跌: {data['change']:+.2f} ({data['pct_chg']:+.2f}%)")
            print(f"  开盘: {data['open']:.2f}")
            print(f"  最高: {data['high']:.2f}")
            print(f"  最低: {data['low']:.2f}")
            print(f"  时间: {data['date']} {data['time']}")
        else:
            print(f"\n{code}: 获取失败")
    
    print("\n测试完成!")
