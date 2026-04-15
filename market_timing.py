#!/usr/bin/env python3
"""
择时判断模块 - 大盘择时系统 (data_source版)

【功能】
- 指数趋势判断
- 情绪+指数双因子择时
- 开仓/空仓信号

【强制】所有数据通过 data_source.py 统一入口
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
from data_source import DataSource
from market_emotion import MarketEmotion


class MarketTiming:
    """
    大盘择时系统
    
    综合判断：
    1. 市场情绪（涨停家数）
    2. 指数趋势（上证/深证/创业板）
    3. 涨跌分布
    """
    
    def __init__(self):
        self.ds = DataSource()
        self.emotion = MarketEmotion()
        
        # 指数代码
        self.indices = {
            '000001.SH': '上证指数',
            '399001.SZ': '深证成指',
            '399006.SZ': '创业板指',
        }
    
    def get_index_trend(self):
        """
        获取指数趋势
        
        Returns:
            {
                'avg_change': 平均涨跌幅,
                'trend': 'up'/'down'/'flat',
                'details': 各指数详情
            }
        """
        changes = []
        details = []
        
        for code, name in self.indices.items():
            change_data = self.ds.get_real_time_change(code)
            if change_data:
                pct = change_data['pct_change']
                changes.append(pct)
                details.append({
                    'name': name,
                    'code': code,
                    'pct_change': pct,
                    'price': change_data['price']
                })
        
        if not changes:
            return {'avg_change': 0, 'trend': 'flat', 'details': []}
        
        avg_change = sum(changes) / len(changes)
        
        if avg_change >= 1:
            trend = 'up'
        elif avg_change <= -1:
            trend = 'down'
        else:
            trend = 'flat'
        
        return {
            'avg_change': round(avg_change, 2),
            'trend': trend,
            'details': details
        }
    
    def can_trade(self):
        """
        判断是否适合开仓
        
        策略：
        - 情绪不是弱势 + 指数不是下跌趋势 = 可以交易
        - 情绪狂热/活跃 + 指数上涨 = 积极交易
        - 情绪弱势 或 指数大跌 = 空仓观望
        
        Returns:
            {
                'can_trade': bool,
                'level': '积极'/'谨慎'/'观望',
                'reason': 原因说明
            }
        """
        # 1. 获取情绪
        emotion_level = self.emotion.emotion_level()
        emotion_score = self.emotion.emotion_score()
        
        # 2. 获取指数趋势
        index_trend = self.get_index_trend()
        
        # 3. 综合判断
        # 情绪等级权重
        emotion_weights = {
            "🔥狂热": 3,
            "📈活跃": 2,
            "⚖️温和": 1,
            "💤弱势": 0
        }
        emotion_weight = emotion_weights.get(emotion_level, 0)
        
        # 指数趋势权重
        trend_weights = {
            'up': 2,
            'flat': 1,
            'down': 0
        }
        trend_weight = trend_weights.get(index_trend['trend'], 0)
        
        # 综合得分
        total_score = emotion_weight + trend_weight
        
        if total_score >= 4:
            return {
                'can_trade': True,
                'level': '积极',
                'reason': f'情绪{emotion_level}，指数{index_trend["trend"]}，适合积极交易'
            }
        elif total_score >= 2:
            return {
                'can_trade': True,
                'level': '谨慎',
                'reason': f'情绪{emotion_level}，指数{index_trend["trend"]}，建议谨慎交易'
            }
        else:
            return {
                'can_trade': False,
                'level': '观望',
                'reason': f'情绪{emotion_level}，指数{index_trend["trend"]}，建议空仓观望'
            }
    
    def get_timing_signal(self):
        """
        获取择时信号
        
        Returns:
            完整择时分析报告
        """
        print("="*60)
        print(f"⏰ 大盘择时信号 - {datetime.now().strftime('%H:%M:%S')}")
        print("="*60)
        
        # 1. 情绪分析
        emotion_level = self.emotion.emotion_level()
        emotion_score = self.emotion.emotion_score()
        
        print(f"\n🌡️ 市场情绪:")
        print(f"  情绪等级: {emotion_level}")
        print(f"  情绪分数: {emotion_score}/100")
        
        # 2. 指数分析
        index_trend = self.get_index_trend()
        
        print(f"\n📈 指数趋势:")
        print(f"  平均涨跌: {index_trend['avg_change']:+.2f}%")
        print(f"  趋势判断: {index_trend['trend']}")
        
        for idx in index_trend['details']:
            emoji = "📈" if idx['pct_change'] >= 0 else "📉"
            print(f"  {emoji} {idx['name']}: {idx['pct_change']:+.2f}%")
        
        # 3. 交易建议
        signal = self.can_trade()
        
        print(f"\n🎯 交易建议:")
        print(f"  是否开仓: {'✅可以' if signal['can_trade'] else '❌否'}")
        print(f"  建议等级: {signal['level']}")
        print(f"  理由: {signal['reason']}")
        
        print("="*60)
        
        return {
            'emotion': {
                'level': emotion_level,
                'score': emotion_score
            },
            'index': index_trend,
            'signal': signal
        }


# ============ 测试 ============
if __name__ == "__main__":
    timing = MarketTiming()
    
    # 获取择时信号
    report = timing.get_timing_signal()
    
    print("\n" + "="*60)
    print("测试完成")
    print("="*60)
