#!/usr/bin/env python3
"""
自动建仓信号模块 - 综合判断建仓时机 (data_source版)

【功能】
- 检查标的是否进入动态区间
- 检查市场情绪
- 检查大盘择时
- 检查量能健康度
- 周期股额外条件

【强制】所有数据通过 data_source.py 统一入口
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
from data_source import DataSource
from dynamic_valuation import DynamicValuation
from market_emotion import MarketEmotion
from market_timing import MarketTiming


class AutoEntrySignal:
    """
    自动建仓信号系统
    
    综合判断：
    1. 股价进入动态区间
    2. 市场情绪≥温和
    3. 大盘择时允许
    4. 量能健康
    5. 周期股额外条件
    """
    
    def __init__(self):
        self.ds = DataSource()
        self.dv = DynamicValuation()
        self.emotion = MarketEmotion()
        self.timing = MarketTiming()
    
    def check_volume_health(self, ts_code, min_turnover=0.05, max_turnover=0.15):
        """
        检查量能健康度
        
        Args:
            ts_code: 股票代码
            min_turnover: 最低换手率（默认5%）
            max_turnover: 最高换手率（默认15%）
            
        Returns:
            {'healthy': bool, 'turnover': 换手率, 'reason': 原因}
        """
        # 简化：用成交额估算
        quote = self.ds.get_real_time_quote(ts_code)
        if not quote:
            return {'healthy': False, 'turnover': 0, 'reason': '无法获取数据'}
        
        volume = quote.get('volume', 0)  # 手
        # 简化估算换手率（假设流通盘为成交量的20倍）
        estimated_float = volume * 20  # 股
        turnover = (volume * 100) / estimated_float if estimated_float > 0 else 0
        
        if turnover < min_turnover:
            return {'healthy': False, 'turnover': turnover, 'reason': f'换手率{turnover:.2%}过低'}
        elif turnover > max_turnover:
            return {'healthy': False, 'turnover': turnover, 'reason': f'换手率{turnover:.2%}过高，可能放量暴跌'}
        else:
            return {'healthy': True, 'turnover': turnover, 'reason': '量能健康'}
    
    def check_sector_flow(self, ts_code, days=3):
        """
        检查板块资金流向（周期股/高估值股额外条件）
        
        简化版：检查该股票近几日是否资金净流入
        实际应从Tushare获取板块资金流向
        
        Returns:
            {'pass': bool, 'reason': 原因}
        """
        # 简化：默认通过，实际需接入板块资金流数据
        config = self.dv.stock_config.get(ts_code, {})
        if config.get('type') in ['cyclical', 'growth'] and config.get('warning'):
            # 周期股/高估值成长股需要额外检查
            # 这里简化处理，实际应检查板块资金
            return {'pass': True, 'reason': '板块资金检查（简化版默认通过）'}
        
        return {'pass': True, 'reason': '非周期股，无需额外检查'}
    
    def generate_entry_signal(self, ts_code):
        """
        生成单只标的的建仓信号
        
        Returns:
            完整信号报告
        """
        config = self.dv.stock_config.get(ts_code)
        if not config:
            return None
        
        result = {
            'code': ts_code,
            'name': config['name'],
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'checks': {},
            'can_enter': False,
            'reason': []
        }
        
        # 1. 检查动态区间
        range_info = self.dv.calculate_range(ts_code)
        if not range_info:
            result['checks']['range'] = {'pass': False, 'reason': '无法计算区间'}
            return result
        
        result['checks']['range'] = {
            'pass': range_info['in_range'],
            'current': range_info['current'],
            'range': f"{range_info['low']:.2f}-{range_info['high']:.2f}",
            'reason': '价格在区间内' if range_info['in_range'] else f'价格{range_info["current"]:.2f}不在区间{range_info["low"]:.2f}-{range_info["high"]:.2f}'
        }
        
        if not range_info['in_range']:
            result['reason'].append('价格未进入合理区间')
        
        # 2. 检查市场情绪
        emotion_level = self.emotion.emotion_level()
        emotion_ok = emotion_level in ['🔥狂热', '📈活跃', '⚖️温和']
        result['checks']['emotion'] = {
            'pass': emotion_ok,
            'level': emotion_level,
            'reason': f'情绪{emotion_level}' + ('，适合交易' if emotion_ok else '，不建议开仓')
        }
        
        if not emotion_ok:
            result['reason'].append(f'情绪弱势({emotion_level})')
        
        # 3. 检查大盘择时
        timing_signal = self.timing.can_trade()
        result['checks']['timing'] = {
            'pass': timing_signal['can_trade'],
            'level': timing_signal['level'],
            'reason': timing_signal['reason']
        }
        
        if not timing_signal['can_trade']:
            result['reason'].append(f'择时不允许({timing_signal["level"]})')
        
        # 4. 检查量能
        volume_check = self.check_volume_health(ts_code)
        result['checks']['volume'] = volume_check
        
        if not volume_check['healthy']:
            result['reason'].append(f'量能不健康({volume_check["reason"]})')
        
        # 5. 周期股/高估值股额外条件
        sector_check = self.check_sector_flow(ts_code)
        result['checks']['sector'] = sector_check
        
        if not sector_check['pass']:
            result['reason'].append(f'板块资金不满足({sector_check["reason"]})')
        
        # 综合判断
        all_pass = all([
            range_info['in_range'],
            emotion_ok,
            timing_signal['can_trade'],
            volume_check['healthy'],
            sector_check['pass']
        ])
        
        result['can_enter'] = all_pass
        
        if all_pass:
            result['reason'] = ['✅ 所有条件满足，建议建仓']
        
        return result
    
    def scan_all_signals(self):
        """
        扫描所有标的的建仓信号
        
        Returns:
            所有信号报告
        """
        signals = []
        
        for ts_code in self.dv.stock_config.keys():
            # 排除降级观察的标的
            config = self.dv.stock_config.get(ts_code, {})
            if config.get('downgrade'):
                continue
            
            signal = self.generate_entry_signal(ts_code)
            if signal:
                signals.append(signal)
        
        # 按是否可建仓排序
        signals.sort(key=lambda x: (not x['can_enter'], x['code']))
        
        return signals
    
    def get_entry_recommendations(self, top_n=5):
        """
        获取建仓推荐列表
        
        Returns:
            可建仓标的列表
        """
        signals = self.scan_all_signals()
        recommendations = [s for s in signals if s['can_enter']]
        return recommendations[:top_n]


# ============ 测试 ============
if __name__ == "__main__":
    aes = AutoEntrySignal()
    
    print("="*70)
    print("🦅 自动建仓信号系统 - 全扫描")
    print("="*70)
    
    signals = aes.scan_all_signals()
    
    print("\n【所有标的信号】")
    for s in signals:
        status = "✅可建仓" if s['can_enter'] else "❌不满足"
        print(f"\n{s['name']} ({s['code']}) {status}")
        
        for check_name, check_result in s['checks'].items():
            icon = "✓" if check_result.get('pass') else "✗"
            print(f"  {icon} {check_name}: {check_result.get('reason', '')}")
        
        if not s['can_enter']:
            print(f"  原因: {'; '.join(s['reason'])}")
    
    # 推荐列表
    print("\n" + "="*70)
    print("【建仓推荐】")
    recommendations = aes.get_entry_recommendations()
    if recommendations:
        for i, r in enumerate(recommendations, 1):
            print(f"{i}. {r['name']} ({r['code']})")
    else:
        print("  暂无推荐标的")
    
    print("\n" + "="*70)
