#!/usr/bin/env python3
"""
情绪周期模块 - 市场温度判断 (data_source版)

【功能】
- 涨停家数统计
- 涨跌分布分析
- 市场情绪分级（狂热/活跃/温和/弱势）
- 赚钱效应判断

【强制】所有数据通过 data_source.py 统一入口
盘中实时数据 → 新浪财经（简化版）
盘后完整分析 → Tushare
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
from data_source import DataSource


class MarketEmotion:
    """
    市场情绪分析
    
    盘中：基于持仓+关注列表的涨停情况估算
    盘后：基于Tushare全市场数据精确计算
    """
    
    def __init__(self):
        self.ds = DataSource()
        # 指数代码
        self.index_codes = {
            'sh000001': '上证指数',
            'sz399001': '深证成指',
            'sz399006': '创业板指',
        }
    
    def get_limit_up_count(self, watch_list=None):
        """
        获取涨停家数（简化版）
        
        由于新浪实时获取全市场涨停列表性能差，
        采用抽样统计：监控持仓+关注列表+昨日涨停
        
        Args:
            watch_list: 额外关注列表 [(code, name), ...]
            
        Returns:
            {
                'count': 涨停数,
                'stocks': 涨停股票列表,
                'sample_size': 样本数量
            }
        """
        from stock_selector import StockSelector
        
        selector = StockSelector()
        selector.load_yesterday_limits()
        
        # 获取实时涨停
        limits = selector.get_real_time_limit_up(watch_list)
        
        # 估算全市场涨停数（基于样本推算）
        # A股约5000只，我们监控约100只，涨停率可推算
        sample_size = len(selector.yesterday_limits)
        if watch_list:
            sample_size += len(watch_list)
        
        # 添加持仓
        try:
            from auto_decision import HOLDINGS
            sample_size += len(HOLDINGS)
        except:
            pass
        
        return {
            'count': len(limits),
            'stocks': limits,
            'sample_size': max(sample_size, 1),
            'estimated_total': len(limits) * 50  # 粗略估算：样本*50
        }
    
    def get_index_change(self):
        """
        获取主要指数涨跌幅
        
        Returns:
            指数涨跌情况列表
        """
        indices = []
        
        for sina_code, name in self.index_codes.items():
            # 新浪指数代码转Tushare格式
            if sina_code.startswith('sh'):
                ts_code = sina_code[2:] + '.SH'
            else:
                ts_code = sina_code[2:] + '.SZ'
            
            change = self.ds.get_real_time_change(ts_code)
            if change:
                indices.append({
                    'name': name,
                    'code': ts_code,
                    'price': change['price'],
                    'change': change['change'],
                    'pct_change': change['pct_change']
                })
        
        return indices
    
    def emotion_level(self, limit_count=None):
        """
        判断市场情绪等级
        
        基于涨停家数（估算值）分级：
        - 🔥狂热: >=50只涨停
        - 📈活跃: 30-49只涨停
        - ⚖️温和: 15-29只涨停
        - 💤弱势: <15只涨停
        
        Args:
            limit_count: 涨停数，为None时自动获取
            
        Returns:
            情绪等级描述
        """
        if limit_count is None:
            limit_data = self.get_limit_up_count()
            limit_count = limit_data.get('estimated_total', 0)
        
        if limit_count >= 50:
            return "🔥狂热"
        elif limit_count >= 30:
            return "📈活跃"
        elif limit_count >= 15:
            return "⚖️温和"
        else:
            return "💤弱势"
    
    def emotion_score(self):
        """
        计算情绪分数（0-100）
        
        综合考虑：
        - 涨停家数（40%）
        - 指数涨跌（30%）
        - 涨跌比（30%，简化版）
        """
        score = 50  # 基准分
        
        # 1. 涨停家数贡献（0-40分）
        limit_data = self.get_limit_up_count()
        limit_count = limit_data.get('estimated_total', 0)
        
        if limit_count >= 100:
            score += 40
        elif limit_count >= 50:
            score += 30
        elif limit_count >= 30:
            score += 20
        elif limit_count >= 15:
            score += 10
        else:
            score += 0
        
        # 2. 指数涨跌贡献（0-30分）
        indices = self.get_index_change()
        if indices:
            avg_change = sum(i['pct_change'] for i in indices) / len(indices)
            if avg_change >= 2:
                score += 30
            elif avg_change >= 1:
                score += 20
            elif avg_change >= 0:
                score += 10
            elif avg_change >= -1:
                score += 0
            else:
                score -= 10
        
        # 3. 涨跌比（简化，基于样本）
        # 实际应从全市场计算，这里用涨停数估算
        if limit_count >= 50:
            score += 10
        elif limit_count >= 30:
            score += 5
        
        return max(0, min(100, score))
    
    def can_trade(self):
        """
        判断是否适合开仓
        
        策略：
        - 情绪狂热/活跃/温和 → 可以交易
        - 情绪弱势 → 空仓观望
        
        Returns:
            bool
        """
        emotion = self.emotion_level()
        return emotion in ["🔥狂热", "📈活跃", "⚖️温和"]
    
    def get_market_report(self):
        """
        生成市场情绪报告
        
        盘中快速判断市场温度
        """
        print("="*60)
        print(f"🌡️ 市场情绪报告 - {datetime.now().strftime('%H:%M:%S')}")
        print("="*60)
        
        # 1. 涨停统计
        limit_data = self.get_limit_up_count()
        print(f"\n📊 涨停统计:")
        print(f"  样本涨停: {limit_data['count']} 只")
        print(f"  估算全市场: 约{limit_data['estimated_total']} 只")
        
        if limit_data['stocks']:
            print(f"  涨停股示例:")
            for s in limit_data['stocks'][:5]:
                print(f"    {s['name']} ({s['ts_code']}): {s['board_type']}")
        
        # 2. 指数情况
        indices = self.get_index_change()
        print(f"\n📈 主要指数:")
        for idx in indices:
            emoji = "📈" if idx['pct_change'] >= 0 else "📉"
            print(f"  {emoji} {idx['name']}: {idx['price']:.2f} ({idx['pct_change']:+.2f}%)")
        
        # 3. 情绪判断
        emotion = self.emotion_level(limit_data['estimated_total'])
        score = self.emotion_score()
        can_trade = self.can_trade()
        
        print(f"\n🎯 情绪判断:")
        print(f"  情绪等级: {emotion}")
        print(f"  情绪分数: {score}/100")
        print(f"  交易建议: {'✅可以开仓' if can_trade else '❌空仓观望'}")
        
        print("="*60)
        
        return {
            'emotion': emotion,
            'score': score,
            'can_trade': can_trade,
            'limit_count': limit_data['estimated_total'],
            'indices': indices
        }


# ============ 测试 ============
if __name__ == "__main__":
    emotion = MarketEmotion()
    
    # 生成情绪报告
    report = emotion.get_market_report()
    
    # 测试交易决策
    print(f"\n交易决策: {'可以交易' if report['can_trade'] else '建议空仓'}")
