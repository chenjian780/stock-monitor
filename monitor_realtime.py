#!/usr/bin/env python3
"""
实时监控脚本 - 猎手模式 (data_source版)
每5分钟扫描一次，发现异动立即推送

【强制】所有数据通过 data_source.py 统一入口
盘中实时数据 → 新浪财经
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

import json
from datetime import datetime
from data_source import DataSource
from pusher import FeishuPusher

# 配置
CHAT_ID = "oc_89478fa81425f2e0d0050ca4744ebb5a"

# 持仓股票（代码, 名称, 成本价, 止损价）
HOLDINGS = [
    ('000001.SZ', '平安银行', 11.05, 0),
    ('601318.SH', '中国平安', 57.531, 0),
    ('000420.SZ', '吉林化纤', 5.003, 0),
]

# 今日关注标的（连板候选+冲高候选）
WATCH_LIST = [
    # 连板候选
    ('002107.SZ', '沃华医药'),
    ('002328.SZ', '新朋股份'),
    ('000078.SZ', '海王生物'),
    ('000889.SZ', '中嘉博创'),
    ('002962.SZ', '五方光电'),
    ('601811.SH', '新华文轩'),
    ('002580.SZ', '圣阳股份'),
    # 冲高候选
    ('605005.SH', '合兴股份'),
    ('600791.SH', '京能置业'),
    ('603158.SH', '腾龙股份'),
    ('600218.SH', '全柴动力'),
    ('601069.SH', '西部黄金'),
    ('002806.SZ', '华锋股份'),
    ('603588.SH', '高能环境'),
    ('000795.SZ', '英洛华'),
]

# 历史数据（用于比较）
history = {}


class RealtimeMonitor:
    """实时行情监控 - 使用统一数据源"""
    
    def __init__(self):
        self.ds = DataSource()  # 统一数据源入口
        self.pusher = FeishuPusher(CHAT_ID)
    
    def get_price(self, ts_code):
        """获取实时价格 - 通过data_source"""
        return self.ds.get_real_time_quote(ts_code)
    
    def is_limit_up(self, ts_code):
        """判断是否涨停"""
        return self.ds.is_limit_up(ts_code)
    
    def check_holdings(self):
        """检查持仓股"""
        alerts = []
        for code, name, cost, stop in HOLDINGS:
            data = self.get_price(code)
            if not data:
                continue
            
            price = data['price']
            change_pct = data['pct_change']
            
            # 止损提醒
            if stop > 0 and price <= stop:
                alerts.append({
                    'type': '止损',
                    'emoji': '🚨',
                    'msg': f'🚨 {name}({code})触发止损！现价{price:.2f}元，止损线{stop:.2f}元'
                })
            
            # 涨停提醒
            elif data.get('is_limit_up'):
                alerts.append({
                    'type': '涨停',
                    'emoji': '🔥',
                    'msg': f'🔥 {name}({code})涨停！{price:.2f}元 (+{change_pct:.2f}%)'
                })
            
            # 大涨提醒
            elif change_pct >= 5:
                alerts.append({
                    'type': '大涨',
                    'emoji': '📈',
                    'msg': f'📈 {name}({code})大涨{change_pct:.2f}%！现价{price:.2f}元'
                })
            
            # 大跌提醒
            elif change_pct <= -5:
                alerts.append({
                    'type': '大跌',
                    'emoji': '📉',
                    'msg': f'📉 {name}({code})大跌{change_pct:.2f}%！现价{price:.2f}元'
                })
        
        return alerts
    
    def check_watchlist(self):
        """检查关注标的"""
        alerts = []
        for code, name in WATCH_LIST:
            data = self.get_price(code)
            if not data:
                continue
            
            price = data['price']
            change_pct = data['pct_change']
            
            # 涨停提醒
            if data.get('is_limit_up'):
                alerts.append({
                    'type': '涨停',
                    'emoji': '🔥',
                    'msg': f'🔥 {name}({code})涨停！{price:.2f}元 (+{change_pct:.2f}%)'
                })
            # 强势上涨
            elif change_pct >= 5:
                alerts.append({
                    'type': '强势',
                    'emoji': '📈',
                    'msg': f'📈 {name}({code})强势上涨！{price:.2f}元 (+{change_pct:.2f}%)'
                })
            # 异动（突然拉升3%+）
            elif change_pct >= 3:
                alerts.append({
                    'type': '异动',
                    'emoji': '⚡',
                    'msg': f'⚡ {name}({code})异动拉升！{price:.2f}元 (+{change_pct:.2f}%)'
                })
        
        return alerts
    
    def scan_market(self):
        """扫描市场热点"""
        hot_stocks = []
        
        # 扫描关注列表
        for code, name in WATCH_LIST:
            data = self.get_price(code)
            if data:
                hot_stocks.append({
                    'name': name,
                    'code': code,
                    'price': data['price'],
                    'change_pct': data['pct_change'],
                    'is_limit_up': data.get('is_limit_up', False)
                })
        
        # 按涨跌幅排序
        hot_stocks.sort(key=lambda x: x['change_pct'], reverse=True)
        return hot_stocks
    
    def get_limit_up_list(self):
        """获取实时涨停列表"""
        return self.ds.get_real_time_limit_list()
    
    def run(self):
        """运行监控"""
        now = datetime.now().strftime('%H:%M')
        print(f'\n⏰ 实时监控 {now}')
        print('='*60)
        
        # 1. 检查持仓
        holding_alerts = self.check_holdings()
        if holding_alerts:
            print('\n🚨 持仓提醒：')
            for alert in holding_alerts:
                print(f'  {alert["msg"]}')
                # 重要提醒推送飞书
                if alert['type'] in ['止损', '涨停']:
                    self.pusher.push_message(f"{alert['emoji']} 持仓{alert['type']}", alert['msg'])
        
        # 2. 检查关注标的
        watch_alerts = self.check_watchlist()
        if watch_alerts:
            print('\n🔥 关注标的提醒：')
            for alert in watch_alerts:
                print(f'  {alert["msg"]}')
                # 涨停推送飞书
                if alert['type'] == '涨停':
                    self.pusher.push_message(f"{alert['emoji']} 关注标{alert['type']}", alert['msg'])
        
        # 3. 扫描市场热点
        hot = self.scan_market()
        if hot:
            print('\n📊 市场热点 TOP10：')
            for i, s in enumerate(hot[:10], 1):
                limit_tag = '🔥' if s['is_limit_up'] else ''
                print(f'  {i:2}. {s["name"]}: {s["price"]:.2f}元 ({s["change_pct"]:+.2f}%) {limit_tag}')
        
        # 4. 实时涨停列表
        limit_list = self.get_limit_up_list()
        if limit_list:
            print(f'\n📈 实时涨停: {len(limit_list)} 只')
            for s in limit_list[:5]:
                print(f'  🔥 {s["name"]} ({s["ts_code"]}): {s["price"]:.2f}元 ({s["pct_change"]:+.2f}%)')
        
        if not holding_alerts and not watch_alerts and not hot:
            print('  暂无异常')
        
        print('='*60)
        return {
            'holding_alerts': holding_alerts,
            'watch_alerts': watch_alerts,
            'hot_stocks': hot[:10],
            'limit_up_count': len(limit_list)
        }


def main():
    """主函数"""
    monitor = RealtimeMonitor()
    monitor.run()


if __name__ == '__main__':
    main()
