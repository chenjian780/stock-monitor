#!/usr/bin/env python3
"""
data_source.py - 统一数据源入口
盘中实时数据 → 新浪财经
盘后分析数据 → Tushare
任何模块禁止直接访问新浪、Tushare、Tavily接口
"""

import requests
import re
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union

# ============ 配置 ============
TUSHARE_TOKEN = os.environ.get('TUSHARE_TOKEN', '2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da')
SINA_BASE_URL = 'https://hq.sinajs.cn'
TUSHARE_BASE_URL = 'http://api.tushare.pro'

# ============ 工具函数 ============
def _ts_code_to_sina(ts_code: str) -> str:
    """Tushare代码转新浪代码"""
    c, ex = ts_code.split('.')
    return f"sz{c}" if ex == 'SZ' else f"sh{c}"

def _sina_to_ts_code(sina_code: str) -> str:
    """新浪代码转Tushare代码"""
    prefix = sina_code[:2]
    code = sina_code[2:]
    return f"{code}.SZ" if prefix == 'sz' else f"{code}.SH"

# ============ 新浪财经 - 实时数据 ============

class SinaDataSource:
    """新浪财经实时数据源"""
    
    @staticmethod
    def get_real_time_price(ts_code: str) -> Optional[float]:
        """
        获取实时价格
        
        Args:
            ts_code: Tushare格式代码，如 '000001.SZ'
            
        Returns:
            当前价格，失败返回None
        """
        data = SinaDataSource._get_real_time_data(ts_code)
        return data['price'] if data else None
    
    @staticmethod
    def get_real_time_change(ts_code: str) -> Optional[Dict]:
        """
        获取实时涨跌幅
        
        Returns:
            {'change': 涨跌额, 'pct_change': 涨跌幅%, 'pre_close': 昨收}
        """
        data = SinaDataSource._get_real_time_data(ts_code)
        if not data:
            return None
        
        change = data['price'] - data['pre_close']
        pct_change = (change / data['pre_close']) * 100
        
        return {
            'change': round(change, 2),
            'pct_change': round(pct_change, 2),
            'pre_close': data['pre_close'],
            'price': data['price']
        }
    
    @staticmethod
    def is_limit_up(ts_code: str) -> Optional[bool]:
        """
        判断是否涨停
        
        Returns:
            True=涨停, False=未涨停, None=获取失败
        """
        data = SinaDataSource._get_real_time_data(ts_code)
        if not data:
            return None
        
        # 涨停判断：涨幅>=9.5%（考虑ST股）
        change_pct = ((data['price'] - data['pre_close']) / data['pre_close']) * 100
        
        # 主板10%，创业板科创板20%，ST 5%
        if ts_code.startswith('300') or ts_code.startswith('688'):
            return change_pct >= 19.5
        elif 'ST' in data.get('name', ''):
            return change_pct >= 4.5
        else:
            return change_pct >= 9.5
    
    @staticmethod
    def get_real_time_volume(ts_code: str) -> Optional[Dict]:
        """
        获取实时成交量
        
        Returns:
            {'volume': 成交量(手), 'amount': 成交额(元), 'turnover': 换手率%}
        """
        data = SinaDataSource._get_real_time_data(ts_code)
        if not data:
            return None
        
        return {
            'volume': data['volume'],  # 手
            'amount': data['amount'],  # 元
            'turnover': data.get('turnover')  # 换手率%
        }
    
    @staticmethod
    def get_limit_up_list() -> List[Dict]:
        """
        获取实时涨停列表
        
        Returns:
            涨停股票列表 [{'ts_code', 'name', 'price', 'pct_change'}]
        """
        # 获取全市场实时数据（通过新浪批量接口）
        # 新浪限制，分批获取
        all_stocks = []
        
        # 沪市主板
        for i in range(600000, 604000, 100):
            codes = [f"sh{j:06d}" for j in range(i, min(i+100, 604000))]
            stocks = SinaDataSource._batch_get_real_time(codes)
            all_stocks.extend(stocks)
        
        # 深市主板
        for i in range(0, 4000, 100):
            codes = [f"sz{j:06d}" for j in range(i, min(i+100, 4000))]
            stocks = SinaDataSource._batch_get_real_time(codes)
            all_stocks.extend(stocks)
        
        # 创业板
        for i in range(300000, 301000, 100):
            codes = [f"sz{j:06d}" for j in range(i, min(i+100, 301000))]
            stocks = SinaDataSource._batch_get_real_time(codes)
            all_stocks.extend(stocks)
        
        # 筛选涨停
        limit_up = []
        for stock in all_stocks:
            if stock.get('is_limit_up'):
                limit_up.append({
                    'ts_code': stock['ts_code'],
                    'name': stock['name'],
                    'price': stock['price'],
                    'pct_change': stock['pct_change'],
                    'volume': stock['volume'],
                    'amount': stock['amount']
                })
        
        # 按涨跌幅排序
        limit_up.sort(key=lambda x: x['pct_change'], reverse=True)
        return limit_up
    
    @staticmethod
    def get_real_time_quote(ts_code: str) -> Optional[Dict]:
        """
        获取完整实时行情
        
        Returns:
            完整行情数据字典
        """
        return SinaDataSource._get_real_time_data(ts_code)
    
    @staticmethod
    def _get_real_time_data(ts_code: str) -> Optional[Dict]:
        """内部：获取新浪实时数据"""
        sina_code = _ts_code_to_sina(ts_code)
        url = f"{SINA_BASE_URL}/list={sina_code}"
        
        headers = {
            'Referer': 'https://finance.sina.com.cn',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        try:
            r = requests.get(url, headers=headers, timeout=5)
            r.encoding = 'gb2312'
            
            match = re.search(r'var hq_\w+="([^"]+)"', r.text)
            if not match:
                return None
            
            data = match.group(1).split(',')
            if len(data) < 33:
                return None
            
            # 解析新浪数据格式
            # 0:名称, 1:开盘价, 2:昨收, 3:当前价, 4:最高价, 5:最低价, 6:竞买价, 7:竞卖价
            # 8:成交量(股), 9:成交额(元), 10:买一量, 11:买一价, 12:买二量, 13:买二价...
            # 20:卖一价, 21:卖一量, 22:卖二价...
            
            name = data[0]
            open_price = float(data[1])
            pre_close = float(data[2])
            price = float(data[3])
            high = float(data[4])
            low = float(data[5])
            volume = int(data[8]) // 100  # 转换为手
            amount = float(data[9])
            
            # 计算涨跌幅
            change = price - pre_close
            pct_change = (change / pre_close) * 100 if pre_close > 0 else 0
            
            # 判断是否涨停
            is_limit = False
            if ts_code.startswith('300') or ts_code.startswith('688'):
                is_limit = pct_change >= 19.5
            elif 'ST' in name or '*ST' in name:
                is_limit = pct_change >= 4.5
            else:
                is_limit = pct_change >= 9.5
            
            return {
                'ts_code': ts_code,
                'name': name,
                'price': price,
                'open': open_price,
                'pre_close': pre_close,
                'high': high,
                'low': low,
                'change': round(change, 2),
                'pct_change': round(pct_change, 2),
                'volume': volume,
                'amount': amount,
                'is_limit_up': is_limit,
                'bid1': float(data[11]) if data[11] else 0,
                'ask1': float(data[21]) if len(data) > 21 and data[21] else 0,
                'timestamp': datetime.now().strftime('%H:%M:%S')
            }
            
        except Exception as e:
            print(f"[Sina Error] {ts_code}: {e}")
            return None
    
    @staticmethod
    def _batch_get_real_time(sina_codes: List[str]) -> List[Dict]:
        """批量获取实时数据"""
        codes_str = ','.join(sina_codes)
        url = f"{SINA_BASE_URL}/list={codes_str}"
        
        headers = {
            'Referer': 'https://finance.sina.com.cn',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        try:
            r = requests.get(url, headers=headers, timeout=10)
            r.encoding = 'gb2312'
            
            results = []
            # 解析多只股票数据
            for match in re.finditer(r'var hq_(\w+)="([^"]+)"', r.text):
                sina_code = match.group(1)
                data_str = match.group(2)
                data = data_str.split(',')
                
                if len(data) < 33:
                    continue
                
                ts_code = _sina_to_ts_code(sina_code)
                name = data[0]
                
                if not name:  # 股票不存在
                    continue
                
                pre_close = float(data[2])
                price = float(data[3])
                change = price - pre_close
                pct_change = (change / pre_close) * 100 if pre_close > 0 else 0
                
                # 判断是否涨停
                is_limit = False
                if ts_code.startswith('300') or ts_code.startswith('688'):
                    is_limit = pct_change >= 19.5
                elif 'ST' in name or '*ST' in name:
                    is_limit = pct_change >= 4.5
                else:
                    is_limit = pct_change >= 9.5
                
                results.append({
                    'ts_code': ts_code,
                    'name': name,
                    'price': price,
                    'pct_change': round(pct_change, 2),
                    'volume': int(data[8]) // 100,
                    'amount': float(data[9]),
                    'is_limit_up': is_limit
                })
            
            return results
            
        except Exception as e:
            print(f"[Sina Batch Error]: {e}")
            return []


# ============ Tushare - 盘后数据 ============

class TushareDataSource:
    """Tushare Pro 盘后数据源"""
    
    def __init__(self, token: str = None):
        self.token = token or TUSHARE_TOKEN
    
    def _call_api(self, api_name: str, params: dict = None, fields: str = "") -> Optional[List[Dict]]:
        """调用Tushare API"""
        try:
            data = {
                "api_name": api_name,
                "token": self.token,
                "params": params or {},
                "fields": fields
            }
            response = requests.post(TUSHARE_BASE_URL, json=data, timeout=30)
            result = response.json()
            
            if result.get("code") != 0:
                print(f"[Tushare API Error] {api_name}: {result.get('msg', '未知错误')}")
                return None
            
            items = result.get("data", {}).get("items", [])
            fields_list = result.get("data", {}).get("fields", [])
            return [dict(zip(fields_list, item)) for item in items]
            
        except Exception as e:
            print(f"[Tushare Error] {api_name}: {e}")
            return None
    
    def get_daily(self, trade_date: str = None) -> List[Dict]:
        """
        获取日线数据（全市场）
        
        Args:
            trade_date: 交易日期 YYYYMMDD，默认昨日
            
        Returns:
            日线数据列表
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        result = self._call_api(
            "daily",
            params={"trade_date": trade_date},
            fields="ts_code,open,high,low,close,pre_close,change,pct_chg,vol,amount,trade_date"
        )
        return result or []
    
    def get_daily_single(self, ts_code: str, trade_date: str = None) -> Optional[Dict]:
        """获取单只股票日线数据"""
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        result = self._call_api(
            "daily",
            params={"ts_code": ts_code, "trade_date": trade_date},
            fields="ts_code,open,high,low,close,pre_close,change,pct_chg,vol,amount,trade_date"
        )
        return result[0] if result else None
    
    def get_top_list(self, trade_date: str = None) -> List[Dict]:
        """
        获取龙虎榜数据
        
        Args:
            trade_date: 交易日期，默认昨日
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        result = self._call_api(
            "top_list",
            params={"trade_date": trade_date},
            fields="ts_code,name,close,pct_change,turnover_rate,amount,l_sell,l_buy,trade_date"
        )
        return result or []
    
    def get_moneyflow(self, trade_date: str = None) -> List[Dict]:
        """
        获取资金流向数据
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        result = self._call_api(
            "moneyflow",
            params={"trade_date": trade_date},
            fields="ts_code,trade_date,buy_sm_amount,sell_sm_amount,buy_md_amount,sell_md_amount,buy_lg_amount,sell_lg_amount,buy_elg_amount,sell_elg_amount,net_mf_amount"
        )
        return result or []
    
    def get_limit_list(self, trade_date: str = None, limit_type: str = 'U') -> List[Dict]:
        """
        获取涨跌停列表（盘后）
        
        Args:
            trade_date: 交易日期
            limit_type: 'U'=涨停, 'D'=跌停
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        result = self._call_api(
            "limit_list",
            params={"trade_date": trade_date, "limit_type": limit_type},
            fields="ts_code,name,close,change,pct_chg,amount,limit_amount,limit_times,trade_date"
        )
        return result or []
    
    def get_stock_basic(self) -> List[Dict]:
        """获取股票基础信息"""
        result = self._call_api(
            "stock_basic",
            params={"exchange": "", "list_status": "L"},
            fields="ts_code,symbol,name,area,industry,list_date"
        )
        return result or []


# ============ 统一入口 ============

class DataSource:
    """
    统一数据源入口
    
    使用示例:
        ds = DataSource()
        
        # 实时数据（新浪财经）
        price = ds.get_real_time_price('000001.SZ')
        change = ds.get_real_time_change('000001.SZ')
        is_limit = ds.is_limit_up('000001.SZ')
        limit_list = ds.get_real_time_limit_list()
        
        # 盘后数据（Tushare）
        daily = ds.get_daily('20250414')
        top_list = ds.get_top_list('20250414')
    """
    
    def __init__(self):
        self.sina = SinaDataSource()
        self.tushare = TushareDataSource()
    
    # ============ 实时数据接口（新浪） ============
    
    def get_real_time_price(self, ts_code: str) -> Optional[float]:
        """获取实时价格"""
        return self.sina.get_real_time_price(ts_code)
    
    def get_real_time_change(self, ts_code: str) -> Optional[Dict]:
        """获取实时涨跌幅"""
        return self.sina.get_real_time_change(ts_code)
    
    def is_limit_up(self, ts_code: str) -> Optional[bool]:
        """判断是否涨停"""
        return self.sina.is_limit_up(ts_code)
    
    def get_real_time_volume(self, ts_code: str) -> Optional[Dict]:
        """获取实时成交量"""
        return self.sina.get_real_time_volume(ts_code)
    
    def get_real_time_limit_list(self) -> List[Dict]:
        """获取实时涨停列表"""
        return self.sina.get_limit_up_list()
    
    def get_real_time_quote(self, ts_code: str) -> Optional[Dict]:
        """获取完整实时行情"""
        return self.sina.get_real_time_quote(ts_code)
    
    # ============ 盘后数据接口（Tushare） ============
    
    def get_daily(self, trade_date: str = None) -> List[Dict]:
        """获取日线数据（全市场）"""
        return self.tushare.get_daily(trade_date)
    
    def get_daily_single(self, ts_code: str, trade_date: str = None) -> Optional[Dict]:
        """获取单只股票日线数据"""
        return self.tushare.get_daily_single(ts_code, trade_date)
    
    def get_top_list(self, trade_date: str = None) -> List[Dict]:
        """获取龙虎榜数据"""
        return self.tushare.get_top_list(trade_date)
    
    def get_moneyflow(self, trade_date: str = None) -> List[Dict]:
        """获取资金流向数据"""
        return self.tushare.get_moneyflow(trade_date)
    
    def get_limit_list(self, trade_date: str = None, limit_type: str = 'U') -> List[Dict]:
        """获取涨跌停列表（盘后）"""
        return self.tushare.get_limit_list(trade_date, limit_type)
    
    def get_stock_basic(self) -> List[Dict]:
        """获取股票基础信息"""
        return self.tushare.get_stock_basic()


# ============ 测试 ============

if __name__ == "__main__":
    print("="*60)
    print("DataSource 统一数据源测试")
    print("="*60)
    
    ds = DataSource()
    
    # 测试实时数据
    print("\n【新浪财经 - 实时数据】")
    test_codes = ['000001.SZ', '601318.SH', '000505.SZ']
    
    for code in test_codes:
        price = ds.get_real_time_price(code)
        change = ds.get_real_time_change(code)
        is_limit = ds.is_limit_up(code)
        
        if price and change:
            status = "🔥涨停" if is_limit else ""
            print(f"{code}: {price:.2f} ({change['pct_change']:+.2f}%) {status}")
    
    # 测试盘后数据
    print("\n【Tushare - 盘后数据】")
    yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
    top_list = ds.get_top_list(yesterday)
    print(f"昨日龙虎榜: {len(top_list)} 只")
    
    if top_list:
        top3 = sorted(top_list, key=lambda x: float(x.get('l_buy', 0) or 0), reverse=True)[:3]
        print("净买入TOP3:")
        for s in top3:
            net = float(s.get('l_buy', 0) or 0) - float(s.get('l_sell', 0) or 0)
            print(f"  {s.get('name')} ({s.get('ts_code')}): {net/10000:.0f}万")
    
    print("\n" + "="*60)
    print("测试完成")
    print("="*60)
