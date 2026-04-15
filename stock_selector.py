#!/usr/bin/env python3
"""
选股信号模块 - 首板/二板/连板识别 (data_source版)

【重要说明】
- 实时只能识别"是否涨停"，无法知道是几板
- 连板高度必须盘后Tushare确认
- 盘中策略：先关注实时涨停，盘后验证连板高度

【强制】所有数据通过 data_source.py 统一入口
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime, timedelta
from data_source import DataSource


class StockSelector:
    """
    选股信号模块
    
    盘中：基于新浪财经实时数据，识别涨停股
    盘后：基于Tushare，确认连板高度、资金流向
    """
    
    def __init__(self):
        self.ds = DataSource()
        self.yesterday_limits = []  # 昨日涨停股（用于判断首板/二板）
    
    def load_yesterday_limits(self):
        """加载昨日涨停股列表（盘后Tushare数据）"""
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        limits = self.ds.get_limit_list(yesterday, limit_type='U')
        self.yesterday_limits = [s.get('ts_code') for s in limits]
        print(f"昨日涨停股: {len(self.yesterday_limits)} 只")
        return self.yesterday_limits
    
    def get_real_time_limit_up(self, watch_list=None):
        """
        获取实时涨停股（优化版：只监控关注列表）
        
        Args:
            watch_list: 关注股票列表 [(code, name), ...]
                       为None时使用默认关注列表
        
        Returns:
            涨停股列表 [{code, name, price, pct_change, board_type}]
        """
        limit_stocks = []
        
        # 默认监控范围：昨日涨停股 + 关注列表 + 持仓
        codes_to_check = set(self.yesterday_limits)
        
        # 使用传入的关注列表或默认列表
        if watch_list:
            for code, name in watch_list:
                codes_to_check.add(code)
        else:
            # 使用默认关注列表（从monitor_realtime导入）
            try:
                from monitor_realtime import WATCH_LIST
                for code, name in WATCH_LIST:
                    codes_to_check.add(code)
            except:
                pass
        
        # 添加持仓股（从auto_decision导入）
        try:
            from auto_decision import HOLDINGS
            for code in HOLDINGS.keys():
                codes_to_check.add(code)
        except:
            pass
        
        print(f"监控范围: {len(codes_to_check)} 只股票")
        
        # 逐个检查
        for code in codes_to_check:
            try:
                quote = self.ds.get_real_time_quote(code)
                if not quote:
                    continue
                
                # 判断是否涨停
                if quote.get('is_limit_up'):
                    # 判断是首板还是连板
                    if code in self.yesterday_limits:
                        board_type = "连板"  # 可能是2板及以上
                    else:
                        board_type = "首板"
                    
                    limit_stocks.append({
                        'ts_code': code,
                        'name': quote.get('name', ''),
                        'price': quote['price'],
                        'pct_change': quote['pct_change'],
                        'board_type': board_type,
                        'volume': quote.get('volume'),
                        'timestamp': quote.get('timestamp')
                    })
            except Exception as e:
                print(f"检查 {code} 失败: {e}")
        
        # 按涨跌幅排序
        limit_stocks.sort(key=lambda x: x['pct_change'], reverse=True)
        return limit_stocks
    
    def get_first_board_candidates(self, min_amount=10000):
        """
        获取首板候选股
        
        策略：
        1. 昨日未涨停
        2. 今日涨停
        3. 成交额大于阈值（默认1亿）
        
        Returns:
            首板候选列表
        """
        candidates = []
        limits = self.get_real_time_limit_up()
        
        print(f"  涨停列表: {len(limits)}只")
        
        for s in limits:
            if s['board_type'] == '首板':
                # 从data_source获取完整数据（含amount字段）
                quote = self.ds.get_real_time_quote(s['ts_code'])
                if quote:
                    amount = quote.get('amount', 0)  # 使用新浪返回的amount（元）
                    s['amount'] = amount
                    if amount >= min_amount * 10000:  # 万元转元
                        candidates.append(s)
        
        return candidates
    
    def get_continuous_board_stocks(self):
        """
        获取连板股（昨日涨停+今日涨停）
        
        ⚠️ 注意：实时只能识别2板，3板及以上需盘后确认
        
        Returns:
            连板股列表
        """
        continuous = []
        limits = self.get_real_time_limit_up()
        
        for s in limits:
            if s['board_type'] == '连板':
                continuous.append(s)
        
        return continuous
    
    def get_final_board_list(self, trade_date=None):
        """
        获取最终连板高度（盘后调用）
        
        使用Tushare limit_list接口，获取准确的连板天数
        
        Args:
            trade_date: 交易日期，默认昨日
            
        Returns:
            带连板高度的涨停列表
        """
        if not trade_date:
            trade_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        
        limits = self.ds.get_limit_list(trade_date, limit_type='U')
        
        # 按连板高度排序
        limits.sort(key=lambda x: x.get('limit_times', 0), reverse=True)
        
        return limits
    
    def analyze_limit_up_reason(self, ts_code, name):
        """
        分析涨停原因（预留接口，后续接入Tavily搜索）
        
        Args:
            ts_code: 股票代码
            name: 股票名称
            
        Returns:
            涨停原因分析
        """
        # TODO: 接入Tavily搜索新闻
        return {
            'ts_code': ts_code,
            'name': name,
            'reason': '待搜索',
            'concept': '待分析'
        }
    
    def scan_and_report(self):
        """
        扫描并生成报告
        
        盘中使用，快速识别涨停机会
        """
        print("="*60)
        print(f"🦅 选股信号扫描 - {datetime.now().strftime('%H:%M:%S')}")
        print("="*60)
        
        # 加载昨日涨停
        self.load_yesterday_limits()
        
        # 获取实时涨停
        print("\n扫描实时涨停...")
        limits = self.get_real_time_limit_up()
        
        if not limits:
            print("  暂无涨停股")
            return {'first_board': [], 'continuous': [], 'total': 0}
        
        # 分类
        first_board = [s for s in limits if s['board_type'] == '首板']
        continuous = [s for s in limits if s['board_type'] == '连板']
        
        # 输出报告
        print(f"\n📊 涨停统计: {len(limits)} 只")
        
        if first_board:
            print(f"\n🔥 首板 ({len(first_board)}只):")
            for s in first_board[:10]:
                print(f"  {s['name']} ({s['ts_code']}): {s['price']:.2f}元")
        
        if continuous:
            print(f"\n🚀 连板 ({len(continuous)}只):")
            for s in continuous:
                print(f"  {s['name']} ({s['ts_code']}): {s['price']:.2f}元 (昨日已涨停)")
        
        print("\n⚠️ 提示：连板高度需盘后Tushare确认")
        print("="*60)
        
        return {
            'first_board': first_board,
            'continuous': continuous,
            'total': len(limits)
        }


# ============ 测试 ============
if __name__ == "__main__":
    selector = StockSelector()
    
    # 测试1：扫描并报告
    result = selector.scan_and_report()
    
    # 测试2：首板候选
    print("\n" + "="*60)
    print("首板候选（成交额>1亿）:")
    candidates = selector.get_first_board_candidates(min_amount=10000)
    for s in candidates[:5]:
        print(f"  {s['name']} ({s['ts_code']})")
    
    # 测试3：盘后连板高度
    print("\n" + "="*60)
    print("昨日连板高度（Tushare数据）:")
    final_list = selector.get_final_board_list()
    for s in final_list[:5]:
        times = s.get('limit_times', 0)
        name = s.get('name', '')
        print(f"  {name}: {times}连板")
