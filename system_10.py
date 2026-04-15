#!/usr/bin/env python3
"""
system_10.py - 龙虾全自动量化交易系统（10阶完整版）

【架构】
10个模块全部统一调用 data_source.DataSource()
盘中实时数据 → 新浪财经
盘后分析数据 → Tushare

【使用】
python3 system_10.py [command] [options]

Commands:
    monitor         实时监控（行情+持仓+情绪）
    select          选股信号（首板/连板）
    intensity       盘口强度分析
    emotion         情绪周期报告
    mainforce       主力行为报告（盘后）
    sector          板块强度报告（盘后）
    timing          择时信号
    position        仓位管理报告
    decision        自动决策（止损/止盈/建仓）
    full            完整报告（所有模块）
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

import argparse
from datetime import datetime

# 导入所有10个模块
from data_source import DataSource
from monitor_realtime import RealtimeMonitor
from stock_selector import StockSelector
from order_intensity import OrderIntensity
from market_emotion import MarketEmotion
from main_force import MainForce
from sector_strength import SectorStrength
from market_timing import MarketTiming
from position_manager import PositionManager
from auto_decision import AutoDecisionSystem


class System10:
    """
    10阶交易系统统一入口
    """
    
    def __init__(self):
        self.ds = DataSource()
        self.modules = {
            'monitor': RealtimeMonitor(),
            'selector': StockSelector(),
            'intensity': OrderIntensity(),
            'emotion': MarketEmotion(),
            'mainforce': MainForce(),
            'sector': SectorStrength(),
            'timing': MarketTiming(),
            'position': PositionManager(),
            'decision': AutoDecisionSystem(),
        }
    
    def cmd_monitor(self):
        """实时监控"""
        print("="*70)
        print("🦅 龙虾量化 - 实时监控")
        print("="*70)
        return self.modules['monitor'].run()
    
    def cmd_select(self):
        """选股信号"""
        print("="*70)
        print("🦅 龙虾量化 - 选股信号")
        print("="*70)
        
        # 1. 原有涨停选股
        result = self.modules['selector'].scan_and_report()
        
        # 2. 动态估值选股（从auto_decision导入标的池）
        print("\n" + "-"*70)
        print("【动态估值选股 - 长线标的池】")
        
        from auto_decision import TARGETS
        from data_source import DataSource
        
        ds = DataSource()
        
        # 计算每只标的的动态区间
        in_range_stocks = []
        for code, info in TARGETS.items():
            quote = ds.get_real_time_quote(code)
            if not quote:
                continue
            
            price = quote['price']
            stock_type = info.get('type', 'value')
            
            # 计算区间
            if stock_type == 'value':
                pe_low = info.get('pe_low', 15)
                pe_high = info.get('pe_high', 30)
                eps = price / 20
                low = eps * pe_low
                high = eps * pe_high
            elif stock_type == 'growth':
                sector_pe = info.get('sector_pe', 30)
                eps = price / sector_pe
                low = eps * sector_pe * 0.9
                high = eps * sector_pe * 1.1
            elif stock_type == 'cyclical':
                pb_low = info.get('pb_low', 1.0)
                pb_high = info.get('pb_high', 2.0)
                book_value = price / 1.5
                low = book_value * pb_low * 1.1
                high = book_value * pb_high
            else:
                continue
            
            # 检查是否在区间内
            if low <= price <= high:
                in_range_stocks.append({
                    'code': code,
                    'name': info['name'],
                    'price': price,
                    'low': low,
                    'high': high,
                    'type': stock_type,
                    'warning': info.get('warning', ''),
                    'downgrade': info.get('downgrade', False)
                })
        
        # 显示结果
        if in_range_stocks:
            print(f"\n进入合理区间的标的（{len(in_range_stocks)}只）:")
            for s in in_range_stocks:
                status = "👀降级观察" if s['downgrade'] else "✅可建仓"
                warning = f" ({s['warning']})" if s['warning'] else ""
                type_name = {'value': '价值', 'growth': '成长', 'cyclical': '周期'}.get(s['type'], '未知')
                print(f"  • {s['name']} ({s['code']}): {s['price']:.2f}元 [{type_name}]{warning} {status}")
                print(f"    区间: {s['low']:.2f}-{s['high']:.2f}元")
        else:
            print("\n  暂无标的进入合理区间")
        
        return result
    
    def cmd_intensity(self, code=None):
        """盘口强度"""
        print("="*70)
        print("🦅 龙虾量化 - 盘口强度分析")
        print("="*70)
        
        if code:
            result = self.modules['intensity'].analyze_stock(code)
            print(f"\n【{code}】")
            print(f"  综合评分: {result['total_score']}分")
            return result
        else:
            # 分析持仓股
            from auto_decision import HOLDINGS
            for code, info in HOLDINGS.items():
                result = self.modules['intensity'].analyze_stock(code)
                print(f"\n【{info['name']} - {code}】")
                print(f"  综合评分: {result['total_score']}分")
            return None
    
    def cmd_emotion(self):
        """情绪周期"""
        print("="*70)
        print("🦅 龙虾量化 - 情绪周期")
        print("="*70)
        return self.modules['emotion'].get_market_report()
    
    def cmd_mainforce(self):
        """主力行为（盘后）"""
        print("="*70)
        print("🦅 龙虾量化 - 主力行为报告")
        print("="*70)
        return self.modules['mainforce'].get_main_force_report(top_n=10)
    
    def cmd_sector(self):
        """板块强度（盘后）"""
        print("="*70)
        print("🦅 龙虾量化 - 板块强度报告")
        print("="*70)
        return self.modules['sector'].get_sector_report()
    
    def cmd_timing(self):
        """择时信号"""
        print("="*70)
        print("🦅 龙虾量化 - 择时信号")
        print("="*70)
        return self.modules['timing'].get_timing_signal()
    
    def cmd_position(self):
        """仓位管理"""
        print("="*70)
        print("🦅 龙虾量化 - 仓位管理")
        print("="*70)
        
        # 构建持仓数据
        from auto_decision import HOLDINGS
        holdings = []
        for code, info in HOLDINGS.items():
            holdings.append({
                'code': code,
                'name': info['name'],
                'shares': info.get('shares', 100),  # 默认100股
                'cost': info['cost'],
                'type': info.get('type', '短线')
            })
        
        return self.modules['position'].get_position_report(holdings)
    
    def cmd_decision(self):
        """自动决策"""
        print("="*70)
        print("🦅 龙虾量化 - 自动决策")
        print("="*70)
        return self.modules['decision'].run_once()
    
    def cmd_full(self):
        """完整报告"""
        print("\n" + "="*70)
        print("🦅 龙虾量化 - 完整交易系统报告")
        print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)
        
        results = {}
        
        # 1. 择时信号（先看大势）
        print("\n" + "-"*70)
        results['timing'] = self.cmd_timing()
        
        # 2. 情绪周期
        print("\n" + "-"*70)
        results['emotion'] = self.cmd_emotion()
        
        # 3. 选股信号
        print("\n" + "-"*70)
        results['select'] = self.cmd_select()
        
        # 4. 自动决策
        print("\n" + "-"*70)
        results['decision'] = self.cmd_decision()
        
        # 5. 仓位管理
        print("\n" + "-"*70)
        results['position'] = self.cmd_position()
        
        print("\n" + "="*70)
        print("报告生成完成")
        print("="*70)
        
        return results


def main():
    """主函数 - 命令行入口"""
    parser = argparse.ArgumentParser(
        description='龙虾全自动量化交易系统（10阶）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python3 system_10.py monitor          # 实时监控
  python3 system_10.py select           # 选股信号
  python3 system_10.py timing           # 择时信号
  python3 system_10.py full             # 完整报告
  python3 system_10.py decision         # 自动决策
        """
    )
    
    parser.add_argument(
        'command',
        choices=['monitor', 'select', 'intensity', 'emotion', 'mainforce', 
                 'sector', 'timing', 'position', 'decision', 'full'],
        help='执行命令'
    )
    
    parser.add_argument(
        '--code', '-c',
        help='股票代码（用于intensity命令）'
    )
    
    args = parser.parse_args()
    
    # 初始化系统
    system = System10()
    
    # 执行命令
    command_map = {
        'monitor': system.cmd_monitor,
        'select': system.cmd_select,
        'intensity': lambda: system.cmd_intensity(args.code),
        'emotion': system.cmd_emotion,
        'mainforce': system.cmd_mainforce,
        'sector': system.cmd_sector,
        'timing': system.cmd_timing,
        'position': system.cmd_position,
        'decision': system.cmd_decision,
        'full': system.cmd_full,
    }
    
    try:
        result = command_map[args.command]()
        
        # 简单结果输出
        if isinstance(result, dict) and 'can_trade' in result:
            print(f"\n💡 交易建议: {'可以交易' if result['can_trade'] else '建议空仓'}")
        
    except Exception as e:
        print(f"\n❌ 执行失败: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
