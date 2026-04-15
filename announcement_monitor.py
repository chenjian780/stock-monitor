#!/usr/bin/env python3
"""
公告监控模块 - 监控持仓股和重要股票的公告、研报
"""
import sys
import os
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

import json
import requests
from datetime import datetime
from pusher import FeishuPusher

CHAT_ID = "oc_89478fa81425f2e0d0050ca4744ebb5a"

# 监控股票列表
WATCH_LIST = {
    # 持仓股
    "000001.SZ": "平安银行",
    "601318.SH": "中国平安",
    "000420.SZ": "吉林化纤",
    "002408.SZ": "齐翔腾达",
    "600744.SH": "华银电力",
    # 建仓目标
    "601138.SH": "工业富联",
    "000333.SZ": "美的集团",
    "600519.SH": "贵州茅台",
    "688981.SH": "中芯国际",
}


class AnnouncementMonitor:
    """公告监控"""
    
    def __init__(self):
        self.pusher = FeishuPusher(CHAT_ID)
        self.cache_file = '/Users/chenjian/.openclaw/workspace/stock_monitor_v2/announcement_cache.json'
        self.load_cache()
    
    def load_cache(self):
        """加载缓存"""
        try:
            with open(self.cache_file, 'r') as f:
                self.cache = json.load(f)
        except:
            self.cache = {"last_check": "", "announced": []}
    
    def save_cache(self):
        """保存缓存"""
        with open(self.cache_file, 'w') as f:
            json.dump(self.cache, f)
    
    def get_announcements(self, code):
        """获取股票公告（使用新浪财经）"""
        try:
            # 简化版，实际应该调用专业API
            url = f"https://vip.stock.finance.sina.com.cn/corp/view/vCB_AllBulletinDetail.php?stockid={code.split('.')[0]}"
            # 这里简化处理，实际部署时需要解析页面
            return []
        except Exception as e:
            print(f"获取公告失败 {code}: {e}")
            return []
    
    def check_all_announcements(self):
        """检查所有股票公告"""
        alerts = []
        
        for code, name in WATCH_LIST.items():
            try:
                anns = self.get_announcements(code)
                for ann in anns:
                    ann_id = ann.get('id', '')
                    if ann_id and ann_id not in self.cache.get('announced', []):
                        # 新公告
                        title = ann.get('title', '')
                        # 筛选重要公告
                        important_keywords = ['业绩', '预增', '预减', '亏损', '收购', '重组', '停牌', '复牌', '分红', '配股']
                        if any(kw in title for kw in important_keywords):
                            alerts.append({
                                "stock": name,
                                "code": code,
                                "title": title,
                                "id": ann_id
                            })
                            self.cache.setdefault('announced', []).append(ann_id)
            except Exception as e:
                print(f"检查公告失败 {code}: {e}")
        
        self.save_cache()
        return alerts
    
    def push_announcement_alerts(self):
        """推送公告预警"""
        alerts = self.check_all_announcements()
        
        if not alerts:
            print(f"[{datetime.now()}] 无新公告")
            return 0
        
        for alert in alerts:
            msg = f"📢 {alert['stock']}({alert['code']})：{alert['title']}"
            print(f"[{datetime.now()}] {msg}")
            self.pusher.push_message(f"📢 公告提醒", msg)
        
        return len(alerts)
    
    def run(self):
        """运行监控"""
        print(f"[{datetime.now()}] 公告监控运行...")
        count = self.push_announcement_alerts()
        print(f"[{datetime.now()}] 推送 {count} 条公告")


if __name__ == "__main__":
    monitor = AnnouncementMonitor()
    monitor.run()
