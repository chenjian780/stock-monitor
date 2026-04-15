#!/usr/bin/env python3
"""
宏观监控模块 - 美联储、汇率、原油、重要事件
影响持仓（航运股、出口股）和建仓目标
"""
import sys
import os
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

import json
import requests
from datetime import datetime
from pusher import FeishuPusher

CHAT_ID = "oc_89478fa81425f2e0d0050ca4744ebb5a"

# 宏观指标配置
MACRO_INDICATORS = {
    "fed_rate": {"name": "美联储利率决议", "impact": "high", "affects": ["成长股", "出口股"]},
    "usdcny": {"name": "人民币汇率", "impact": "high", "affects": ["出口股", "航运股"]},
    "crude_oil": {"name": "原油价格", "impact": "high", "affects": ["航运股", "化工股"]},
    "cpi": {"name": "美国CPI", "impact": "medium", "affects": ["全球市场"]},
    "us_iran": {"name": "美伊局势", "impact": "high", "affects": ["航运股", "石油股"]},
}


class MacroMonitor:
    """宏观监控"""
    
    def __init__(self):
        self.pusher = FeishuPusher(CHAT_ID)
        self.cache_file = '/Users/chenjian/.openclaw/workspace/stock_monitor_v2/macro_cache.json'
    
    def get_crude_price(self):
        """获取原油价格（简化版，使用新浪财经）"""
        try:
            url = "https://hq.sinajs.cn/list=hf_CL"
            response = requests.get(url, timeout=10, headers={'Referer': 'https://finance.sina.com.cn'})
            data = response.text
            # 解析价格
            if 'var hq_str_hf_CL=' in data:
                parts = data.split('"')[1].split(',')
                if len(parts) > 0:
                    price = float(parts[0])
                    change = float(parts[1]) if len(parts) > 1 else 0
                    return {"price": price, "change": change}
        except Exception as e:
            print(f"获取原油价格失败: {e}")
        return None
    
    def get_usdcny_rate(self):
        """获取人民币汇率"""
        try:
            url = "https://hq.sinajs.cn/list=fx_susdcny"
            response = requests.get(url, timeout=10, headers={'Referer': 'https://finance.sina.com.cn'})
            data = response.text
            if 'var hq_str_fx_susdcny=' in data:
                parts = data.split('"')[1].split(',')
                if len(parts) > 1:
                    price = float(parts[1])
                    return {"price": price}
        except Exception as e:
            print(f"获取汇率失败: {e}")
        return None
    
    def check_macro_changes(self):
        """检查宏观数据变化"""
        alerts = []
        
        # 检查原油价格
        crude = self.get_crude_price()
        if crude and abs(crude['change']) > 2:  # 涨跌超2%
            direction = "大涨" if crude['change'] > 0 else "大跌"
            alerts.append({
                "type": "原油",
                "msg": f"🛢️ 原油{direction}{abs(crude['change']):.1f}%，影响你的航运股（招商轮船、中远海能）",
                "impact": "high"
            })
        
        # 检查汇率
        usdcny = self.get_usdcny_rate()
        if usdcny:
            # 简单判断，汇率>7.2为贬值，利好出口
            if usdcny['price'] > 7.2:
                alerts.append({
                    "type": "汇率",
                    "msg": f"💱 人民币贬值至{usdcny['price']:.2f}，利好出口股（工业富联、美的）",
                    "impact": "medium"
                })
        
        return alerts
    
    def push_macro_alerts(self):
        """推送宏观预警"""
        alerts = self.check_macro_changes()
        
        if not alerts:
            print(f"[{datetime.now()}] 无重大宏观变化")
            return 0
        
        for alert in alerts:
            print(f"[{datetime.now()}] {alert['msg']}")
            self.pusher.push_message(f"⚠️ 宏观预警", alert['msg'])
        
        return len(alerts)
    
    def run(self):
        """运行监控"""
        print(f"[{datetime.now()}] 宏观监控运行...")
        count = self.push_macro_alerts()
        print(f"[{datetime.now()}] 推送 {count} 条宏观预警")


if __name__ == "__main__":
    monitor = MacroMonitor()
    monitor.run()
