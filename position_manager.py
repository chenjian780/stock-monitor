#!/usr/bin/env python3
"""
仓位管理模块 - 风险控制核心 (data_source版)

【功能】
- 总资金管理
- 单票仓位限制
- 动态仓位调整（基于情绪）
- 止损线计算

【强制】所有数据通过 data_source.py 统一入口
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
from data_source import DataSource
from market_emotion import MarketEmotion


class PositionManager:
    """
    仓位管理系统
    
    核心规则：
    1. 单票不超过总资金10%
    2. 总仓位根据情绪动态调整
    3. 弱势情绪时空仓或极低仓位
    """
    
    def __init__(self, total_capital=15142.35):
        """
        初始化
        
        Args:
            total_capital: 总资金（默认从截图读取）
        """
        self.total = total_capital
        self.ds = DataSource()
        self.emotion = MarketEmotion()
        
        # 默认配置
        self.config = {
            'max_single_pct': 0.10,      # 单票最大10%
            'max_total_pct': 1.00,        # 最大满仓
            'min_total_pct': 0.00,        # 最小空仓
            'stop_loss_pct': 0.05,        # 默认止损-5%
            'take_profit_pct': 0.10,      # 默认止盈+10%
        }
    
    def get_max_single_position(self):
        """
        获取单票最大仓位
        
        Returns:
            单票最大金额（元）
        """
        return self.total * self.config['max_single_pct']
    
    def get_max_shares(self, price):
        """
        根据价格计算最大可买股数
        
        Args:
            price: 股票价格
            
        Returns:
            最大可买股数（100的整数倍）
        """
        max_amount = self.get_max_single_position()
        max_shares = int(max_amount / price / 100) * 100
        return max(max_shares, 0)
    
    def get_dynamic_position_limit(self):
        """
        获取动态仓位上限（基于情绪）
        
        情绪越好，允许仓位越高
        
        Returns:
            {
                'max_position_pct': 最大仓位比例,
                'max_position_amount': 最大仓位金额,
                'reason': 原因
            }
        """
        emotion_level = self.emotion.emotion_level()
        
        # 情绪与仓位映射
        position_map = {
            "🔥狂热": (0.80, "情绪狂热，可重仓但需防回调"),
            "📈活跃": (0.60, "情绪活跃，可6成仓操作"),
            "⚖️温和": (0.40, "情绪温和，4成仓试探"),
            "💤弱势": (0.00, "情绪弱势，空仓观望")
        }
        
        max_pct, reason = position_map.get(emotion_level, (0.20, "情绪不明，轻仓试探"))
        
        return {
            'max_position_pct': max_pct,
            'max_position_amount': self.total * max_pct,
            'emotion': emotion_level,
            'reason': reason
        }
    
    def calculate_stop_loss(self, cost_price, stock_type='短线'):
        """
        计算止损价格
        
        Args:
            cost_price: 成本价
            stock_type: '短线'/'长线'
            
        Returns:
            止损价格
        """
        if stock_type == '长线':
            stop_pct = 0.15  # 长线-15%
        else:
            stop_pct = 0.05  # 短线-5%
        
        return cost_price * (1 - stop_pct)
    
    def calculate_take_profit(self, cost_price, stock_type='短线'):
        """
        计算止盈价格
        
        Args:
            cost_price: 成本价
            stock_type: '短线'/'长线'
            
        Returns:
            止盈价格
        """
        if stock_type == '长线':
            target_pct = 0.15  # 长线+15%
        else:
            target_pct = 0.10  # 短线+10%
        
        return cost_price * (1 + target_pct)
    
    def get_position_report(self, holdings=None):
        """
        生成仓位管理报告
        
        Args:
            holdings: 当前持仓列表 [{code, name, shares, cost}, ...]
        """
        print("="*60)
        print(f"💰 仓位管理报告 - {datetime.now().strftime('%H:%M:%S')}")
        print("="*60)
        
        # 1. 资金概况
        print(f"\n📊 资金概况:")
        print(f"  总资金: {self.total:,.2f}元")
        print(f"  单票上限: {self.get_max_single_position():,.2f}元 ({self.config['max_single_pct']*100:.0f}%)")
        
        # 2. 动态仓位限制
        dynamic = self.get_dynamic_position_limit()
        print(f"\n🎯 动态仓位:")
        print(f"  当前情绪: {dynamic['emotion']}")
        print(f"  建议仓位: ≤{dynamic['max_position_pct']*100:.0f}%")
        print(f"  建议金额: ≤{dynamic['max_position_amount']:,.2f}元")
        print(f"  理由: {dynamic['reason']}")
        
        # 3. 当前持仓分析
        if holdings:
            total_position = sum(h.get('shares', 0) * h.get('cost', 0) for h in holdings)
            position_pct = total_position / self.total
            
            print(f"\n📈 当前持仓:")
            print(f"  持仓市值: {total_position:,.2f}元")
            print(f"  仓位比例: {position_pct*100:.1f}%")
            
            if position_pct > dynamic['max_position_pct']:
                print(f"  ⚠️ 警告: 当前仓位超过建议上限！")
            
            for h in holdings:
                code = h.get('code', '')
                name = h.get('name', '')
                shares = h.get('shares', 0)
                cost = h.get('cost', 0)
                stock_value = shares * cost
                stock_pct = stock_value / self.total
                
                stop_loss = self.calculate_stop_loss(cost, h.get('type', '短线'))
                take_profit = self.calculate_take_profit(cost, h.get('type', '短线'))
                
                print(f"\n  {name} ({code}):")
                print(f"    持仓: {shares}股 × {cost:.2f}元 = {stock_value:,.2f}元 ({stock_pct*100:.1f}%)")
                print(f"    止损: {stop_loss:.2f}元  止盈: {take_profit:.2f}元")
        else:
            print(f"\n📈 当前持仓: 空仓")
        
        print("="*60)
        
        return {
            'total': self.total,
            'max_single': self.get_max_single_position(),
            'dynamic_limit': dynamic,
            'holdings': holdings
        }


# ============ 测试 ============
if __name__ == "__main__":
    pm = PositionManager(total_capital=15142.35)
    
    # 模拟持仓
    test_holdings = [
        {'code': '000001.SZ', 'name': '平安银行', 'shares': 100, 'cost': 11.05, 'type': '长线'},
        {'code': '601318.SH', 'name': '中国平安', 'shares': 100, 'cost': 57.531, 'type': '长线'},
        {'code': '000420.SZ', 'name': '吉林化纤', 'shares': 400, 'cost': 5.003, 'type': '短线'},
    ]
    
    # 生成仓位报告
    report = pm.get_position_report(test_holdings)
    
    # 测试买入计算
    print("\n" + "="*60)
    print("买入测试:")
    price = 1500.0  # 茅台价格
    max_shares = pm.get_max_shares(price)
    print(f"  茅台({price}元): 最多可买 {max_shares}股 ({max_shares*price:,.2f}元)")
    
    print("\n" + "="*60)
    print("测试完成")
