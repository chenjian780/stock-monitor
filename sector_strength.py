#!/usr/bin/env python3
"""
板块强度模块 - 行业/概念板块分析 (data_source版)

【功能】
- 行业分类获取
- 板块涨跌统计
- 热点板块识别

【强制】所有数据通过 data_source.py 统一入口
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
from collections import defaultdict
from data_source import DataSource


class SectorStrength:
    """
    板块强度分析
    
    基于Tushare行业分类 + 新浪实时价格
    """
    
    def __init__(self):
        self.ds = DataSource()
        # 行业分类缓存
        self.sector_cache = {}
    
    def load_sector_data(self):
        """
        加载行业分类数据
        
        从Tushare获取股票基础信息（含行业）
        """
        if self.sector_cache:
            return self.sector_cache
        
        stocks = self.ds.get_stock_basic()
        
        for stock in stocks:
            ts_code = stock.get('ts_code')
            industry = stock.get('industry', '其他')
            self.sector_cache[ts_code] = {
                'name': stock.get('name', ''),
                'industry': industry,
                'area': stock.get('area', '')
            }
        
        return self.sector_cache
    
    def get_stock_sector(self, ts_code):
        """
        获取股票所属行业
        
        Args:
            ts_code: 股票代码
            
        Returns:
            行业名称
        """
        if not self.sector_cache:
            self.load_sector_data()
        
        info = self.sector_cache.get(ts_code, {})
        return info.get('industry', '其他')
    
    def analyze_sectors(self, stock_list=None):
        """
        分析板块强度
        
        Args:
            stock_list: 股票列表 [(code, name), ...]
                      为None时分析昨日涨停股
                      
        Returns:
            板块强度排行
        """
        from stock_selector import StockSelector
        
        if not stock_list:
            # 获取昨日涨停股
            selector = StockSelector()
            yesterday_limits = selector.get_final_board_list()
            stock_list = [(s['ts_code'], s.get('name', '')) for s in yesterday_limits]
        
        # 加载行业数据
        self.load_sector_data()
        
        # 统计各行业涨停数
        sector_count = defaultdict(lambda: {'count': 0, 'stocks': []})
        
        for code, name in stock_list:
            sector = self.get_stock_sector(code)
            sector_count[sector]['count'] += 1
            sector_count[sector]['stocks'].append(name)
        
        # 排序
        sorted_sectors = sorted(
            sector_count.items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )
        
        return sorted_sectors
    
    def get_hot_sectors(self, top_n=5):
        """
        获取热点板块（基于昨日涨停股行业分布）
        
        Args:
            top_n: 前几名
            
        Returns:
            热点板块列表
        """
        sectors = self.analyze_sectors()
        
        return sectors[:top_n]
    
    def sector_score(self, sector_name):
        """
        计算板块强度评分（0-10分）
        
        基于：
        - 涨停股数量
        - 板块内股票平均涨幅
        
        Returns:
            板块评分
        """
        # 简化版：基于涨停数评分
        sectors = self.analyze_sectors()
        
        for name, data in sectors:
            if name == sector_name:
                count = data['count']
                # 涨停数越多分越高
                if count >= 10:
                    return 10
                elif count >= 5:
                    return 8
                elif count >= 3:
                    return 6
                elif count >= 1:
                    return 4
                else:
                    return 0
        
        return 0
    
    def get_sector_report(self):
        """
        生成板块强度报告
        """
        print("="*60)
        print(f"🔥 板块强度报告")
        print("="*60)
        
        # 加载行业数据
        self.load_sector_data()
        
        # 热点板块
        hot_sectors = self.get_hot_sectors(top_n=10)
        
        print(f"\n📊 热点板块 TOP10:")
        for i, (sector, data) in enumerate(hot_sectors, 1):
            count = data['count']
            stocks = data['stocks'][:5]  # 只显示前5只
            print(f"  {i:2}. {sector}: {count}只涨停")
            print(f"      {', '.join(stocks)}")
        
        print("="*60)
        
        return hot_sectors


# ============ 测试 ============
if __name__ == "__main__":
    sector = SectorStrength()
    
    # 生成板块报告
    report = sector.get_sector_report()
    
    # 测试单只股票行业
    print("\n" + "="*60)
    print("行业查询测试:")
    test_codes = [
        ('000001.SZ', '平安银行'),
        ('601318.SH', '中国平安'),
        ('000505.SZ', '京粮控股'),
    ]
    
    for code, name in test_codes:
        ind = sector.get_stock_sector(code)
        score = sector.sector_score(ind)
        print(f"  {name} ({code}): {ind} (强度{score}分)")
    
    print("\n" + "="*60)
    print("测试完成")
