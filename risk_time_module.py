#!/usr/bin/env python3
"""
风险量化与时序规划模块
整合到猎鹰交易系统
"""
import sys
import os
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

import json
import math
from datetime import datetime, timedelta
from data_source import TushareDataSource

# 配置
TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

# 持仓配置（增加买入时间）
HOLDINGS = {
    "000001.SZ": {"name": "平安银行", "cost": 11.05, "shares": 100, "buy_date": "2026-03-25", "stop_loss": 0.15, "target": 0.10, "type": "长线", "max_hold_days": 90},
    "601318.SH": {"name": "中国平安", "cost": 57.53, "shares": 100, "buy_date": "2026-03-25", "stop_loss": 0.15, "target": 0.15, "type": "长线", "max_hold_days": 90},
    "000420.SZ": {"name": "吉林化纤", "cost": 4.97, "shares": 400, "buy_date": "2026-04-10", "stop_loss": 0.07, "target": 0.10, "type": "短线", "max_hold_days": 7},
    "002408.SZ": {"name": "齐翔腾达", "cost": 6.90, "shares": 300, "buy_date": "2026-04-10", "stop_loss": 0.07, "target": 0.10, "type": "短线", "max_hold_days": 7},
    "600744.SH": {"name": "华银电力", "cost": 7.25, "shares": 500, "buy_date": "2026-04-10", "stop_loss": 0.07, "target": 0.10, "type": "短线", "max_hold_days": 7},
}

# 交易记录（用于计算胜率等）
TRADE_LOG = '/Users/chenjian/.openclaw/workspace/stock_monitor_v2/trade_log.json'


class RiskQuantification:
    """风险量化"""
    
    def __init__(self):
        self.ds = TushareDataSource(TOKEN)
    
    def calculate_portfolio_risk(self, holdings_data):
        """计算组合风险"""
        total_value = 0
        total_cost = 0
        daily_returns = []
        
        for code, info in holdings_data.items():
            value = info['price'] * info['shares']
            cost = info['cost'] * info['shares']
            total_value += value
            total_cost += cost
            
            # 计算日收益率
            if info['cost'] > 0:
                daily_return = (info['price'] - info['cost']) / info['cost']
                daily_returns.append(daily_return)
        
        # 基础指标
        total_profit = total_value - total_cost
        total_profit_pct = (total_profit / total_cost * 100) if total_cost > 0 else 0
        
        # 风险指标
        risk_metrics = {
            "total_value": total_value,
            "total_cost": total_cost,
            "total_profit": total_profit,
            "total_profit_pct": total_profit_pct,
        }
        
        # 如果有历史数据，计算波动率等
        if len(daily_returns) > 1:
            # 简单标准差作为波动率估计
            mean_return = sum(daily_returns) / len(daily_returns)
            variance = sum((r - mean_return) ** 2 for r in daily_returns) / len(daily_returns)
            volatility = math.sqrt(variance)
            risk_metrics["volatility"] = volatility
            
            # 简单VaR估计 (95%置信度，假设正态分布)
            var_95 = mean_return - 1.645 * volatility
            risk_metrics["var_95"] = var_95
        
        return risk_metrics
    
    def calculate_win_rate(self):
        """计算历史胜率"""
        try:
            with open(TRADE_LOG, 'r') as f:
                trades = json.load(f)
            
            if not trades:
                return None
            
            wins = sum(1 for t in trades if t.get('profit', 0) > 0)
            losses = sum(1 for t in trades if t.get('profit', 0) <= 0)
            total = wins + losses
            
            if total == 0:
                return None
            
            avg_profit = sum(t.get('profit', 0) for t in trades if t.get('profit', 0) > 0) / max(wins, 1)
            avg_loss = sum(abs(t.get('profit', 0)) for t in trades if t.get('profit', 0) <= 0) / max(losses, 1)
            
            return {
                "win_rate": wins / total * 100,
                "total_trades": total,
                "wins": wins,
                "losses": losses,
                "profit_factor": avg_profit / max(avg_loss, 0.01),
                "avg_profit": avg_profit,
                "avg_loss": avg_loss
            }
        except:
            return None
    
    def get_risk_report(self, holdings_data):
        """生成风险报告"""
        risk = self.calculate_portfolio_risk(holdings_data)
        win_stats = self.calculate_win_rate()
        
        lines = [
            "📊 风险量化报告",
            "-"*40,
            f"组合市值: {risk['total_value']:.0f}元",
            f"组合成本: {risk['total_cost']:.0f}元",
            f"总盈亏: {risk['total_profit']:+.0f}元 ({risk['total_profit_pct']:+.2f}%)",
        ]
        
        if 'volatility' in risk:
            lines.append(f"波动率: {risk['volatility']*100:.2f}%")
        
        if win_stats:
            lines.extend([
                "",
                f"历史胜率: {win_stats['win_rate']:.1f}% ({win_stats['wins']}/{win_stats['total_trades']})",
                f"盈亏比: {win_stats['profit_factor']:.2f}",
            ])
        
        return "\n".join(lines)


class TimeBasedPlanning:
    """时序规划"""
    
    def __init__(self):
        self.today = datetime.now()
    
    def get_hold_days(self, buy_date_str):
        """计算持有天数"""
        buy_date = datetime.strptime(buy_date_str, "%Y-%m-%d")
        return (self.today - buy_date).days
    
    def check_time_stop_loss(self, code, info):
        """检查时间止损"""
        hold_days = self.get_hold_days(info['buy_date'])
        max_days = info.get('max_hold_days', 7 if info['type'] == '短线' else 90)
        
        if hold_days >= max_days:
            return {
                "type": "时间止损",
                "emoji": "⏰",
                "action": "评估",
                "msg": f"⏰ 时间止损：{info['name']} 已持有{hold_days}天（限{max_days}天），建议评估是否继续持有",
                "hold_days": hold_days
            }
        return None
    
    def get_time_planning_report(self):
        """生成时序规划报告"""
        lines = ["📅 时序规划报告", "-"*40]
        
        for code, info in HOLDINGS.items():
            hold_days = self.get_hold_days(info['buy_date'])
            max_days = info.get('max_hold_days', 7 if info['type'] == '短线' else 90)
            remaining = max_days - hold_days
            
            status = "🟢" if remaining > 3 else "🟡" if remaining > 0 else "🔴"
            lines.append(f"{status} {info['name']}: 已持有{hold_days}天，剩余{remaining}天")
        
        return "\n".join(lines)
    
    def get_upcoming_events(self):
        """获取 upcoming 事件"""
        events = []
        
        # 检查是否有持仓股即将到时间止损
        for code, info in HOLDINGS.items():
            hold_days = self.get_hold_days(info['buy_date'])
            max_days = info.get('max_hold_days', 7 if info['type'] == '短线' else 90)
            remaining = max_days - hold_days
            
            if remaining <= 2 and remaining >= 0:
                events.append({
                    "type": "时间警告",
                    "stock": info['name'],
                    "msg": f"{info['name']} 还有{remaining}天到时间止损线"
                })
        
        return events


class SelfConstraint:
    """自我约束 - 轻量级提醒，非强制"""
    
    CONSTRAINTS = {
        "max_position_pct": 0.20,  # 单股最大仓位20%（仅提醒）
        "daily_loss_reminder": 0.03,  # 单日亏损3%提醒（非停止）
    }
    
    def __init__(self):
        self.today = datetime.now().strftime("%Y-%m-%d")
        self.daily_log = f'/Users/chenjian/.openclaw/workspace/stock_monitor_v2/daily_{self.today}.json'
    
    def get_daily_stats(self):
        """获取当日统计"""
        try:
            with open(self.daily_log, 'r') as f:
                return json.load(f)
        except:
            return {"trades": [], "total_loss": 0}
    
    def get_constraint_report(self):
        """生成约束报告 - 仅提醒，不限制"""
        stats = self.get_daily_stats()
        daily_loss = stats.get('total_loss', 0)
        
        lines = ["🛡️ 交易提醒", "-"*40]
        lines.append("✅ 交易权限正常（无强制限制）")
        
        # 仅提醒，不限制
        if daily_loss <= -0.03:
            lines.append(f"⚠️ 当日亏损已达{daily_loss*100:.1f}%，注意风险")
        
        lines.extend([
            "",
            f"当日交易: {len(stats.get('trades', []))}笔",
            f"当日盈亏: {daily_loss*100:.2f}%",
            "",
            "💡 建议：单股仓位不超过20%，保持分散",
        ])
        
        return "\n".join(lines)


def get_comprehensive_risk_report():
    """获取综合风险报告"""
    risk_q = RiskQuantification()
    time_p = TimeBasedPlanning()
    constraint = SelfConstraint()
    
    # 获取实时持仓数据
    from analyzer_v2 import StockAnalyzerV2
    analyzer = StockAnalyzerV2()
    
    holdings_data = {}
    for code, info in HOLDINGS.items():
        result = analyzer.analyze(code, info['name'])
        if result and result['price'] > 0:
            holdings_data[code] = {
                **info,
                'price': result['price'],
                'pct_chg': result['pct_chg']
            }
    
    # 生成报告
    lines = [
        "="*50,
        "🦅 猎鹰风险量化与时序规划报告",
        f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "="*50,
        "",
    ]
    
    # 风险量化
    if holdings_data:
        lines.append(risk_q.get_risk_report(holdings_data))
        lines.append("")
    
    # 时序规划
    lines.append(time_p.get_time_planning_report())
    lines.append("")
    
    # 自我约束
    lines.append(constraint.get_constraint_report())
    
    # 即将到来的事件
    events = time_p.get_upcoming_events()
    if events:
        lines.extend(["", "⚠️ 即将到期提醒", "-"*40])
        for e in events:
            lines.append(f"• {e['msg']}")
    
    lines.append("")
    lines.append("="*50)
    
    return "\n".join(lines)


if __name__ == "__main__":
    print(get_comprehensive_risk_report())
