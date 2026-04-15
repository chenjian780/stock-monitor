#!/usr/bin/env python3
"""
动态估值模块 - 计算标的合理区间 (data_source版)

【功能】
- 价值股：PE分位计算
- 成长股：行业均值±偏差
- 周期股：PB分位+周期调整

【强制】所有数据通过 data_source.py 统一入口
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime, timedelta
from data_source import DataSource


class DynamicValuation:
    """
    动态估值系统
    
    根据标的类型计算合理价格区间
    """
    
    def __init__(self):
        self.ds = DataSource()
        
        # 标的分类配置
        self.stock_config = {
            # 消费-价值股（PE分位）
            '000858.SZ': {'type': 'value', 'name': '五粮液', 'category': '消费'},
            '000568.SZ': {'type': 'value', 'name': '泸州老窖', 'category': '消费', 'downgrade': True},
            '000333.SZ': {'type': 'value', 'name': '美的集团', 'category': '消费'},
            '000651.SZ': {'type': 'value', 'name': '格力电器', 'category': '消费'},
            '000538.SZ': {'type': 'value', 'name': '云南白药', 'category': '消费'},
            
            # 科技-成长股（行业均值±10%）
            '000063.SZ': {'type': 'growth', 'name': '中兴通讯', 'category': '科技', 'sector_avg_pe': 35},
            '000100.SZ': {'type': 'cyclical', 'name': 'TCL科技', 'category': '科技', 'warning': '周期股，ROE波动大'},
            '000725.SZ': {'type': 'cyclical', 'name': '京东方A', 'category': '科技', 'warning': '周期股，ROE波动大'},
            '688981.SH': {'type': 'growth', 'name': '中芯国际', 'category': '科技', 'sector_avg_pe': 80, 'warning': '硬科技，高估值'},
            
            # 新能源-成长股
            '000591.SZ': {'type': 'growth', 'name': '太阳能', 'category': '新能源', 'sector_avg_pe': 25},
            '000155.SZ': {'type': 'growth', 'name': '川能动力', 'category': '新能源', 'sector_avg_pe': 30, 'warning': '成长股，估值偏高'},
            
            # 制造-价值股
            '000425.SZ': {'type': 'value', 'name': '徐工机械', 'category': '制造'},
            '000157.SZ': {'type': 'value', 'name': '中联重科', 'category': '制造'},
            
            # 原标的（动态监控）
            '600519.SH': {'type': 'value', 'name': '贵州茅台', 'category': '消费'},
            '601138.SH': {'type': 'growth', 'name': '工业富联', 'category': '科技', 'sector_avg_pe': 25},
        }
    
    def get_value_range(self, ts_code, pe_low=15, pe_high=30, eps_estimate=None):
        """
        价值股合理区间（基于PE）
        
        Args:
            ts_code: 股票代码
            pe_low: 低估值PE（默认15）
            pe_high: 高估值PE（默认30）
            eps_estimate: 预估EPS，None时使用当前价格反推
            
        Returns:
            {'low': 区间下限, 'high': 区间上限, 'current': 当前价}
        """
        quote = self.ds.get_real_time_quote(ts_code)
        if not quote:
            return None
        
        current_price = quote['price']
        
        # 简化处理：使用当前PE作为基准
        # 实际应从Tushare获取历史PE数据计算分位
        # 这里用固定PE区间估算
        
        if eps_estimate:
            eps = eps_estimate
        else:
            # 简化：假设当前PE为20，反推EPS
            eps = current_price / 20
        
        low_price = eps * pe_low
        high_price = eps * pe_high
        
        return {
            'low': round(low_price, 2),
            'high': round(high_price, 2),
            'current': current_price,
            'in_range': low_price <= current_price <= high_price
        }
    
    def get_growth_range(self, ts_code, sector_avg_pe, growth_rate=0.1):
        """
        成长股合理区间（基于行业均值±偏差）
        
        Args:
            ts_code: 股票代码
            sector_avg_pe: 行业平均PE
            growth_rate: 业绩增速（默认10%）
            
        Returns:
            {'low': 区间下限, 'high': 区间上限, 'current': 当前价}
        """
        quote = self.ds.get_real_time_quote(ts_code)
        if not quote:
            return None
        
        current_price = quote['price']
        
        # 简化：使用当前价格反推EPS
        current_pe = current_price / (current_price / (sector_avg_pe * (1 + growth_rate)))
        eps = current_price / max(current_pe, 1)
        
        # 合理PE区间：行业均值±10%，再叠加增速
        pe_low = sector_avg_pe * 0.9 * (1 + growth_rate)
        pe_high = sector_avg_pe * 1.1 * (1 + growth_rate)
        
        low_price = eps * pe_low
        high_price = eps * pe_high
        
        return {
            'low': round(low_price, 2),
            'high': round(high_price, 2),
            'current': current_price,
            'in_range': low_price <= current_price <= high_price
        }
    
    def get_cyclical_range(self, ts_code, pb_low=1.0, pb_high=2.0):
        """
        周期股合理区间（基于PB）
        
        Args:
            ts_code: 股票代码
            pb_low: 低估值PB（默认1.0）
            pb_high: 高估值PB（默认2.0）
            
        Returns:
            {'low': 区间下限, 'high': 区间上限, 'current': 当前价}
        """
        quote = self.ds.get_real_time_quote(ts_code)
        if not quote:
            return None
        
        current_price = quote['price']
        
        # 简化：假设每股净资产为价格/PB
        # 周期股区间下限提高10%（规避风险）
        book_value = current_price / 1.5  # 假设当前PB为1.5
        
        low_price = book_value * pb_low * 1.1  # 下限+10%
        high_price = book_value * pb_high
        
        return {
            'low': round(low_price, 2),
            'high': round(high_price, 2),
            'current': current_price,
            'in_range': low_price <= current_price <= high_price
        }
    
    def calculate_range(self, ts_code):
        """
        计算单只标的的合理区间
        
        Returns:
            完整区间信息
        """
        config = self.stock_config.get(ts_code)
        if not config:
            return None
        
        stock_type = config['type']
        
        if stock_type == 'value':
            result = self.get_value_range(ts_code)
        elif stock_type == 'growth':
            sector_pe = config.get('sector_avg_pe', 30)
            result = self.get_growth_range(ts_code, sector_pe)
        elif stock_type == 'cyclical':
            result = self.get_cyclical_range(ts_code)
        else:
            return None
        
        if result:
            result['code'] = ts_code
            result['name'] = config['name']
            result['type'] = stock_type
            result['category'] = config['category']
            result['warning'] = config.get('warning', '')
            result['downgrade'] = config.get('downgrade', False)
        
        return result
    
    def scan_all_targets(self):
        """
        扫描所有标的的合理区间
        
        Returns:
            所有标的的区间信息
        """
        results = []
        
        for ts_code in self.stock_config.keys():
            result = self.calculate_range(ts_code)
            if result:
                results.append(result)
        
        # 按是否在区间内排序
        results.sort(key=lambda x: (not x['in_range'], x['code']))
        
        return results
    
    def get_entry_candidates(self):
        """
        获取可建仓候选（价格在区间内）
        
        Returns:
            可建仓标的列表
        """
        all_results = self.scan_all_targets()
        candidates = [r for r in all_results if r['in_range']]
        
        # 排除降级观察的标的
        candidates = [c for c in candidates if not c.get('downgrade')]
        
        return candidates


# ============ 测试 ============
if __name__ == "__main__":
    dv = DynamicValuation()
    
    print("="*70)
    print("🦅 动态估值系统 - 标的区间扫描")
    print("="*70)
    
    results = dv.scan_all_targets()
    
    print("\n【所有标的区间】")
    for r in results:
        status = "✅可建仓" if r['in_range'] else "⏸️观望"
        warning = f" ({r['warning']})" if r['warning'] else ""
        downgrade = " [降级观察]" if r.get('downgrade') else ""
        
        print(f"\n{r['name']} ({r['code']}) - {r['category']}{warning}{downgrade}")
        print(f"  当前: {r['current']:.2f}元  区间: {r['low']:.2f}-{r['high']:.2f}元  {status}")
    
    # 可建仓候选
    print("\n" + "="*70)
    print("【可建仓候选】")
    candidates = dv.get_entry_candidates()
    if candidates:
        for c in candidates:
            print(f"  ✅ {c['name']} ({c['code']}): {c['current']:.2f}元")
    else:
        print("  暂无标的进入合理区间")
    
    print("\n" + "="*70)
