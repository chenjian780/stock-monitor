#!/usr/bin/env python3
"""
猎鹰股票交易系统 v3.0 - 云服务器版本
路径自适应，支持 macOS 和 Linux
"""
import sys
import os

# 自动检测并设置路径
WORKSPACE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WORKSPACE_DIR)

import json
import subprocess
from datetime import datetime

# 统一配置
CONFIG = {
    "version": "3.0-cloud",
    "name": "猎鹰股票交易系统",
    "chat_id": "oc_89478fa81425f2e0d0050ca4744ebb5a",
    
    # 持仓配置（根据最新截图更新）
    "holdings": {
        "000001.SZ": {"name": "平安银行", "cost": 11.05, "stop_loss": 0.15, "target": 0.10, "type": "长线"},
        "601318.SH": {"name": "中国平安", "cost": 57.53, "stop_loss": 0.15, "target": 0.15, "type": "长线"},
        "000420.SZ": {"name": "吉林化纤", "cost": 4.97, "stop_loss": 0.07, "target": 0.10, "type": "短线"},
    },
    
    # 动态建仓目标（12只标的池）
    "targets": {
        # 消费价值股
        "600519.SH": {"name": "贵州茅台", "type": "value", "pe_low": 25, "pe_high": 35, "note": "白酒龙头"},
        "000858.SZ": {"name": "五粮液", "type": "value", "pe_low": 15, "pe_high": 25, "note": "浓香型白酒"},
        "000333.SZ": {"name": "美的集团", "type": "value", "pe_low": 12, "pe_high": 18, "note": "家电龙头"},
        "000651.SZ": {"name": "格力电器", "type": "value", "pe_low": 10, "pe_high": 15, "note": "空调龙头"},
        "000538.SZ": {"name": "云南白药", "type": "value", "pe_low": 20, "pe_high": 30, "note": "中药品牌"},
        
        # 科技成长/周期股
        "688981.SH": {"name": "中芯国际", "type": "growth", "sector_pe": 80, "note": "芯片制造"},
        "000063.SZ": {"name": "中兴通讯", "type": "growth", "sector_pe": 25, "note": "通信设备"},
        "000100.SZ": {"name": "TCL科技", "type": "cyclical", "pb_low": 1.0, "pb_high": 1.8, "warning": "周期股，ROE波动大", "note": "面板周期"},
        "000725.SZ": {"name": "京东方A", "type": "cyclical", "pb_low": 1.0, "pb_high": 1.5, "warning": "周期股，ROE波动大", "note": "面板龙头"},
        
        # 新能源
        "000591.SZ": {"name": "太阳能", "type": "growth", "sector_pe": 18, "note": "光伏电站"},
        "000155.SZ": {"name": "川能动力", "type": "growth", "sector_pe": 25, "warning": "估值偏高", "note": "锂电+风电"},
        
        # 制造价值股
        "000425.SZ": {"name": "徐工机械", "type": "value", "pe_low": 12, "pe_high": 18, "note": "工程机械"},
        "000157.SZ": {"name": "中联重科", "type": "value", "pe_low": 12, "pe_high": 18, "note": "工程机械"},
        
        # 降级观察
        "000568.SZ": {"name": "泸州老窖", "type": "value", "pe_low": 15, "pe_high": 25, "downgrade": True, "note": "浓香型白酒，降级观察"},
    },
    
    # 关注板块
    "sectors": ["银行", "新能源", "电力", "化工", "白酒", "家电", "芯片", "工程机械"],
}


class FalconTradingSystem:
    """猎鹰交易系统 - 云服务器版本"""
    
    def __init__(self):
        self.config = CONFIG
        self.workspace = WORKSPACE_DIR
        print(f"🦅 {self.config['name']} v{self.config['version']}")
        print(f"📁 工作目录: {self.workspace}")
        print("="*50)
    
    def run_morning_report(self):
        """早盘报告"""
        print("\n📊 早盘报告生成中...")
        # 云服务器版本简化实现
        from datetime import datetime
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        print(f"⏰ {now}")
        print("\n【持仓概览】")
        for code, info in self.config['holdings'].items():
            print(f"  {code} {info['name']}: 成本{info['cost']}元 {info['type']}")
        
        print("\n【建仓目标池】")
        for code, info in self.config['targets'].items():
            warning = f" ⚠️{info.get('warning','')}" if info.get('warning') else ""
            downgrade = " 👀降级观察" if info.get('downgrade') else ""
            print(f"  {code} {info['name']}: {info['type']}{warning}{downgrade}")
        
        print("\n✅ 早盘报告完成")
        return True
    
    def run_close_report(self):
        """收盘复盘"""
        print("\n📈 收盘复盘生成中...")
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        print(f"⏰ {now}")
        print("\n【今日持仓检查】")
        # 简化版本，实际应调用数据接口
        print("  请查看截图更新持仓数据")
        print("\n✅ 收盘复盘完成")
        return True
    
    def run_status(self):
        """系统状态"""
        print("\n🔍 系统状态检查")
        print(f"  工作目录: {self.workspace}")
        print(f"  Python版本: {sys.version}")
        print(f"  持仓数量: {len(self.config['holdings'])}")
        print(f"  目标池数量: {len(self.config['targets'])}")
        print("\n✅ 系统正常")
        return True
    
    def run_help(self):
        """帮助信息"""
        print("""
🦅 猎鹰股票交易系统 v3.0 - 云服务器版

用法: python3 falcon_cloud.py <命令>

命令:
  morning    早盘报告 (08:30)
  close      收盘复盘 (15:30)
  status     系统状态检查
  help       显示帮助

示例:
  python3 falcon_cloud.py morning
  python3 falcon_cloud.py status
        """)


def main():
    """主入口"""
    falcon = FalconTradingSystem()
    
    if len(sys.argv) < 2:
        falcon.run_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == "morning":
        falcon.run_morning_report()
    elif command == "close":
        falcon.run_close_report()
    elif command == "status":
        falcon.run_status()
    elif command == "help":
        falcon.run_help()
    else:
        print(f"❌ 未知命令: {command}")
        falcon.run_help()


if __name__ == "__main__":
    main()
