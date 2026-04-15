#!/usr/bin/env python3
"""
自主决策监控系统 - 实时触发 + 极简建议
止损/止盈/建仓 条件触发 → 即时推送 → 学习反馈

【强制】所有数据通过 data_source.py 统一入口
盘中实时决策 → 新浪财经
盘后分析复盘 → Tushare
"""
import sys
import os
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

import json
import time
from datetime import datetime
from data_source import DataSource
from pusher import FeishuPusher

# 配置
CHAT_ID = "oc_89478fa81425f2e0d0050ca4744ebb5a"

# 持仓配置（代码, 名称, 成本价, 止损线%, 目标收益%）
HOLDINGS = {
    "000001.SZ": {"name": "平安银行", "cost": 11.05, "stop_loss": 0.15, "target": 0.10, "type": "长线"},
    "601318.SH": {"name": "中国平安", "cost": 57.53, "stop_loss": 0.15, "target": 0.15, "type": "长线"},
    "000420.SZ": {"name": "吉林化纤", "cost": 4.97, "stop_loss": 0.07, "target": 0.10, "type": "短线"},
}

# 建仓目标（代码, 名称, 动态区间配置）
# 策略：不再死守固定低价，改为动态合理区间监控
TARGETS = {
    # 原标的（动态监控）
    "600519.SH": {"name": "贵州茅台", "type": "value", "pe_low": 25, "pe_high": 40},
    "601138.SH": {"name": "工业富联", "type": "growth", "sector_pe": 25},
    "000333.SZ": {"name": "美的集团", "type": "value", "pe_low": 12, "pe_high": 20},
    "688981.SH": {"name": "中芯国际", "type": "growth", "sector_pe": 80},
    
    # 新长线标的池（12只）
    # 消费-价值股
    "000858.SZ": {"name": "五粮液", "type": "value", "pe_low": 15, "pe_high": 30},
    "000568.SZ": {"name": "泸州老窖", "type": "value", "pe_low": 15, "pe_high": 30, "downgrade": True},
    "000651.SZ": {"name": "格力电器", "type": "value", "pe_low": 8, "pe_high": 15},
    "000538.SZ": {"name": "云南白药", "type": "value", "pe_low": 15, "pe_high": 25},
    
    # 科技-成长股/周期股
    "000063.SZ": {"name": "中兴通讯", "type": "growth", "sector_pe": 35},
    "000100.SZ": {"name": "TCL科技", "type": "cyclical", "pb_low": 1.0, "pb_high": 2.0, "warning": "周期股"},
    "000725.SZ": {"name": "京东方A", "type": "cyclical", "pb_low": 1.0, "pb_high": 2.0, "warning": "周期股"},
    
    # 新能源-成长股
    "000591.SZ": {"name": "太阳能", "type": "growth", "sector_pe": 25},
    "000155.SZ": {"name": "川能动力", "type": "growth", "sector_pe": 30, "warning": "估值偏高"},
    
    # 制造-价值股
    "000425.SZ": {"name": "徐工机械", "type": "value", "pe_low": 10, "pe_high": 20},
    "000157.SZ": {"name": "中联重科", "type": "value", "pe_low": 10, "pe_high": 20},
}

# 学习记录文件
LEARNING_FILE = '/Users/chenjian/.openclaw/workspace/stock_monitor_v2/learning_log.json'


class AutoDecisionSystem:
    """自主决策系统 - 使用统一数据源"""
    
    def __init__(self):
        self.ds = DataSource()  # 统一数据源入口
        self.pusher = FeishuPusher(CHAT_ID)
        self.triggered = set()  # 已触发的避免重复推送
        
    def load_learning(self):
        """加载学习记录"""
        if os.path.exists(LEARNING_FILE):
            with open(LEARNING_FILE, 'r') as f:
                return json.load(f)
        return {"decisions": [], "stats": {"total": 0, "win": 0, "loss": 0}}
    
    def save_learning(self, data):
        """保存学习记录"""
        with open(LEARNING_FILE, 'w') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def check_stop_loss(self, code, info, price):
        """检查止损"""
        stop_price = info['cost'] * (1 - info['stop_loss'])
        if price <= stop_price:
            loss_pct = (price - info['cost']) / info['cost'] * 100
            return {
                "type": "止损",
                "emoji": "🔴",
                "action": "卖出",
                "msg": f"🔴 止损：{info['name']}({code}) 成本{info['cost']:.2f}→现价{price:.2f}（{loss_pct:+.2f}%），建议卖出"
            }
        return None
    
    def check_take_profit(self, code, info, price):
        """检查止盈"""
        target_price = info['cost'] * (1 + info['target'])
        if price >= target_price:
            profit_pct = (price - info['cost']) / info['cost'] * 100
            return {
                "type": "止盈",
                "emoji": "🟢",
                "action": "卖出",
                "msg": f"🟢 止盈：{info['name']}({code}) 成本{info['cost']:.2f}→现价{price:.2f}（+{profit_pct:.2f}%），建议卖出"
            }
        return None
    
    def check_entry(self, code, info, price):
        """检查建仓（动态区间版）"""
        # 计算动态合理区间
        stock_type = info.get('type', 'value')
        
        if stock_type == 'value':
            # 价值股：PE区间
            pe_low = info.get('pe_low', 15)
            pe_high = info.get('pe_high', 30)
            # 简化：假设当前PE为(price/eps)，反推合理价格
            eps = price / 20  # 假设PE20
            low_price = eps * pe_low
            high_price = eps * pe_high
        elif stock_type == 'growth':
            # 成长股：行业均值±10%
            sector_pe = info.get('sector_pe', 30)
            eps = price / sector_pe
            low_price = eps * sector_pe * 0.9
            high_price = eps * sector_pe * 1.1
        elif stock_type == 'cyclical':
            # 周期股：PB区间，下限+10%
            pb_low = info.get('pb_low', 1.0)
            pb_high = info.get('pb_high', 2.0)
            book_value = price / 1.5  # 假设当前PB1.5
            low_price = book_value * pb_low * 1.1  # 下限+10%
            high_price = book_value * pb_high
        else:
            return None
        
        # 检查是否在区间内
        if low_price <= price <= high_price:
            # 额外检查：降级观察的标的需更严格
            if info.get('downgrade'):
                return {
                    "type": "建仓观察",
                    "emoji": "👀",
                    "action": "观察",
                    "msg": f"👀 {info['name']}({code})进入区间{low_price:.2f}-{high_price:.2f}，但已降级观察，暂不建仓"
                }
            
            # 周期股/高估值股额外警告
            warning = info.get('warning', '')
            warning_msg = f"({warning})" if warning else ""
            
            return {
                "type": "建仓",
                "emoji": "🎯",
                "action": "买入",
                "msg": f"🎯 建仓：{info['name']}({code}) 现价{price:.2f}在区间{low_price:.2f}-{high_price:.2f}内{warning_msg}，建议买入"
            }
        
        return None
    
    def scan_and_decide(self):
        """扫描并决策 - 使用新浪财经实时数据"""
        decisions = []
        
        # 1. 检查持仓（止损/止盈）- 实时数据
        for code, info in HOLDINGS.items():
            try:
                # 使用新浪财经实时数据
                quote = self.ds.get_real_time_quote(code)
                if not quote:
                    print(f"[警告] 无法获取 {code} 实时数据")
                    continue
                
                price = quote['price']
                change = quote['pct_change']
                key = f"{code}_{price:.2f}"
                
                print(f"  {info['name']}({code}): {price:.2f} ({change:+.2f}%)")
                
                # 检查止损
                signal = self.check_stop_loss(code, info, price)
                if signal and key not in self.triggered:
                    decisions.append(signal)
                    self.triggered.add(key)
                    continue
                
                # 检查止盈
                signal = self.check_take_profit(code, info, price)
                if signal and key not in self.triggered:
                    decisions.append(signal)
                    self.triggered.add(key)
                    
            except Exception as e:
                print(f"检查 {code} 失败: {e}")
        
        # 2. 检查建仓目标 - 实时数据（动态区间版）
        print("\n  建仓目标监控（动态区间）:")
        for code, info in TARGETS.items():
            try:
                quote = self.ds.get_real_time_quote(code)
                if not quote:
                    continue
                
                price = quote['price']
                key = f"target_{code}_{price:.2f}"
                
                # 显示标的类型和区间
                stock_type = info.get('type', 'value')
                type_name = {'value': '价值股', 'growth': '成长股', 'cyclical': '周期股'}.get(stock_type, '未知')
                print(f"  {info['name']}({code}): {price:.2f}元 [{type_name}]")
                
                signal = self.check_entry(code, info, price)
                if signal and key not in self.triggered:
                    decisions.append(signal)
                    self.triggered.add(key)
                    
            except Exception as e:
                print(f"检查 {code} 失败: {e}")
        
        return decisions
    
    def push_decisions(self, decisions):
        """推送决策"""
        if not decisions:
            return
        
        for d in decisions:
            print(f"\n[{datetime.now()}] {d['msg']}")
            self.pusher.push_message(f"{d['emoji']} {d['type']}提醒", d['msg'])
            
            # 记录到学习日志
            learning = self.load_learning()
            learning["decisions"].append({
                "time": datetime.now().isoformat(),
                "type": d['type'],
                "action": d['action'],
                "msg": d['msg'],
                "result": None,
                "feedback": None
            })
            learning["stats"]["total"] += 1
            self.save_learning(learning)
    
    def run_once(self):
        """运行一次扫描"""
        print(f"\n[{datetime.now()}] 自主决策扫描...")
        print("-" * 50)
        print("  持仓监控:")
        decisions = self.scan_and_decide()
        print("-" * 50)
        
        if decisions:
            self.push_decisions(decisions)
            print(f"\n✅ 触发 {len(decisions)} 个决策信号")
        else:
            print(f"\n✓ 无触发条件")
        return len(decisions)


def main():
    """主函数"""
    system = AutoDecisionSystem()
    
    print("="*50)
    print("自主决策监控系统启动 (data_source版)")
    print("="*50)
    print(f"持仓监控: {len(HOLDINGS)} 只")
    print(f"建仓目标: {len(TARGETS)} 只")
    print("数据源: 新浪财经(实时) + Tushare(盘后)")
    print("="*50)
    
    # 立即运行一次
    system.run_once()
    
    print("\n监控完成，定时任务将在盘中自动运行")


if __name__ == "__main__":
    main()
