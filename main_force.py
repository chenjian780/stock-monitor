#!/usr/bin/env python3
"""
主力行为模块 - 龙虎榜/资金流向分析 (data_source版)

【功能】
- 龙虎榜数据获取（机构/游资动向）
- 资金流向分析（主力净流入）
- 主力行为评分

【强制】所有数据通过 data_source.py 统一入口
盘后数据 → Tushare（龙虎榜每日17:00后更新）
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime, timedelta
from data_source import DataSource


class MainForce:
    """
    主力行为分析
    
    全部基于Tushare盘后数据：
    - 龙虎榜：每日17:00后更新
    - 资金流向：盘后统计
    """
    
    def __init__(self):
        self.ds = DataSource()
    
    def get_top_list(self, trade_date=None):
        """
        获取龙虎榜数据
        
        Args:
            trade_date: 交易日期 YYYYMMDD，默认昨日
            
        Returns:
            龙虎榜股票列表
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        return self.ds.get_top_list(trade_date)
    
    def get_money_flow(self, trade_date=None):
        """
        获取资金流向数据
        
        Args:
            trade_date: 交易日期，默认昨日
            
        Returns:
            资金流向列表
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        return self.ds.get_moneyflow(trade_date)
    
    def analyze_top_list(self, trade_date=None, top_n=20):
        """
        分析龙虎榜，识别机构/游资动向
        
        Returns:
            {
                'net_buy_list': 净买入排行,
                'net_sell_list': 净卖出排行,
                'hot_stocks': 热门股
            }
        """
        top_list = self.get_top_list(trade_date)
        
        if not top_list:
            return None
        
        # 计算净买入
        for stock in top_list:
            l_buy = float(stock.get('l_buy', 0) or 0)
            l_sell = float(stock.get('l_sell', 0) or 0)
            stock['net_buy'] = l_buy - l_sell
        
        # 按净买入排序
        net_buy_sorted = sorted(top_list, key=lambda x: x['net_buy'], reverse=True)
        net_sell_sorted = sorted(top_list, key=lambda x: x['net_buy'])
        
        return {
            'net_buy_list': net_buy_sorted[:top_n],
            'net_sell_list': net_sell_sorted[:top_n],
            'total_count': len(top_list),
            'date': trade_date or (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        }
    
    def get_stock_money_flow(self, ts_code, trade_date=None):
        """
        获取单只股票资金流向
        
        Args:
            ts_code: 股票代码
            trade_date: 交易日期
            
        Returns:
            资金流向详情
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        flows = self.ds.get_moneyflow(trade_date)
        
        for flow in flows:
            if flow.get('ts_code') == ts_code:
                return {
                    'ts_code': ts_code,
                    'trade_date': trade_date,
                    'buy_sm': float(flow.get('buy_sm_amount', 0) or 0),  # 小单买入
                    'sell_sm': float(flow.get('sell_sm_amount', 0) or 0),  # 小单卖出
                    'buy_md': float(flow.get('buy_md_amount', 0) or 0),  # 中单买入
                    'sell_md': float(flow.get('sell_md_amount', 0) or 0),  # 中单卖出
                    'buy_lg': float(flow.get('buy_lg_amount', 0) or 0),  # 大单买入
                    'sell_lg': float(flow.get('sell_lg_amount', 0) or 0),  # 大单卖出
                    'buy_elg': float(flow.get('buy_elg_amount', 0) or 0),  # 特大单买入
                    'sell_elg': float(flow.get('sell_elg_amount', 0) or 0),  # 特大单卖出
                    'net_mf': float(flow.get('net_mf_amount', 0) or 0),  # 主力净流入
                }
        
        return None
    
    def calculate_main_force_score(self, ts_code, trade_date=None):
        """
        计算主力行为评分（0-10分）
        
        基于：
        - 龙虎榜净买入（50%）
        - 资金流向（50%）
        
        Returns:
            {
                'score': 主力评分,
                'top_list_score': 龙虎榜得分,
                'money_flow_score': 资金流向得分,
                'details': 详情
            }
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        top_list_score = 0
        money_flow_score = 0
        details = {}
        
        # 1. 龙虎榜得分
        top_list = self.get_top_list(trade_date)
        for stock in top_list:
            if stock.get('ts_code') == ts_code:
                net_buy = float(stock.get('l_buy', 0) or 0) - float(stock.get('l_sell', 0) or 0)
                
                # 净买入越大得分越高
                if net_buy >= 100000000:  # 1亿
                    top_list_score = 10
                elif net_buy >= 50000000:  # 5000万
                    top_list_score = 8
                elif net_buy >= 20000000:  # 2000万
                    top_list_score = 6
                elif net_buy >= 0:
                    top_list_score = 5
                else:
                    top_list_score = 3
                
                details['top_list'] = {
                    'net_buy': net_buy,
                    'rank': '上榜'
                }
                break
        else:
            details['top_list'] = {'net_buy': 0, 'rank': '未上榜'}
        
        # 2. 资金流向得分
        flow = self.get_stock_money_flow(ts_code, trade_date)
        if flow:
            net_mf = flow['net_mf']
            
            # 主力净流入越大得分越高
            if net_mf >= 50000000:  # 5000万
                money_flow_score = 10
            elif net_mf >= 20000000:  # 2000万
                money_flow_score = 8
            elif net_mf >= 5000000:  # 500万
                money_flow_score = 6
            elif net_mf >= 0:
                money_flow_score = 5
            else:
                money_flow_score = 3
            
            details['money_flow'] = {
                'net_mf': net_mf,
                'buy_elg': flow['buy_elg'],  # 特大单买入
                'sell_elg': flow['sell_elg']  # 特大单卖出
            }
        else:
            details['money_flow'] = {'net_mf': 0, 'note': '无数据'}
        
        # 综合评分
        total_score = (top_list_score * 0.5 + money_flow_score * 0.5)
        
        return {
            'score': round(total_score, 2),
            'top_list_score': top_list_score,
            'money_flow_score': money_flow_score,
            'details': details
        }
    
    def get_main_force_report(self, trade_date=None, top_n=10):
        """
        生成主力行为报告
        
        盘后使用，分析当日主力动向
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        print("="*60)
        print(f"🐉 主力行为报告 - {trade_date}")
        print("="*60)
        
        # 1. 龙虎榜概览
        analysis = self.analyze_top_list(trade_date, top_n)
        if not analysis:
            print("\n暂无龙虎榜数据（可能尚未更新）")
            return None
        
        print(f"\n📊 龙虎榜概览:")
        print(f"  上榜股票: {analysis['total_count']} 只")
        
        # 2. 净买入TOP
        print(f"\n💰 净买入 TOP{top_n}:")
        for i, stock in enumerate(analysis['net_buy_list'][:top_n], 1):
            name = stock.get('name', '')
            code = stock.get('ts_code', '')
            net = stock['net_buy'] / 10000  # 万元
            print(f"  {i:2}. {name} ({code}): {net:+.0f}万")
        
        # 3. 净卖出TOP
        print(f"\n📉 净卖出 TOP{top_n}:")
        for i, stock in enumerate(analysis['net_sell_list'][:top_n], 1):
            name = stock.get('name', '')
            code = stock.get('ts_code', '')
            net = stock['net_buy'] / 10000  # 万元
            print(f"  {i:2}. {name} ({code}): {net:+.0f}万")
        
        print("="*60)
        
        return analysis


# ============ 测试 ============
if __name__ == "__main__":
    main_force = MainForce()
    
    # 生成主力行为报告
    report = main_force.get_main_force_report(top_n=5)
    
    # 测试单只股票主力评分
    print("\n" + "="*60)
    print("主力评分测试:")
    test_codes = [
        ('000001.SZ', '平安银行'),
        ('601318.SH', '中国平安'),
    ]
    
    for code, name in test_codes:
        score = main_force.calculate_main_force_score(code)
        if score:
            print(f"\n{name} ({code}):")
            print(f"  主力评分: {score['score']}/10")
            print(f"  龙虎榜: {score['top_list_score']}分")
            print(f"  资金流: {score['money_flow_score']}分")
    
    print("\n" + "="*60)
    print("测试完成")
