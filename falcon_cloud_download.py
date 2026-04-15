#!/usr/bin/env python3
import sys
import os
from datetime import datetime

WORKSPACE = os.path.dirname(os.path.abspath(__file__))

print(f"🦅 猎鹰股票交易系统 v3.0 - 云服务器版")
print(f"📁 工作目录: {WORKSPACE}")
print(f"⏰ 当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("="*50)

HOLDINGS = {
    "000001.SZ": {"name": "平安银行", "cost": 11.05, "shares": 100},
    "601318.SH": {"name": "中国平安", "cost": 57.53, "shares": 100},
    "000420.SZ": {"name": "吉林化纤", "cost": 4.97, "shares": 400},
}

TARGETS = {
    "600519.SH": {"name": "贵州茅台", "type": "value"},
    "000858.SZ": {"name": "五粮液", "type": "value"},
    "000333.SZ": {"name": "美的集团", "type": "value"},
    "688981.SH": {"name": "中芯国际", "type": "growth"},
    "000100.SZ": {"name": "TCL科技", "type": "cyclical", "warning": "周期股"},
}

if len(sys.argv) < 2:
    print("
用法: python3 falcon_cloud.py <命令>")
    print("命令: status | holdings | targets")
    sys.exit(0)

cmd = sys.argv[1]

if cmd == "status":
    print("
✅ 系统正常")
    print(f"  持仓数量: {len(HOLDINGS)}")
    print(f"  目标池数量: {len(TARGETS)}")
    
elif cmd == "holdings":
    print("
📊 当前持仓:")
    for code, info in HOLDINGS.items():
        print(f"  {code} {info['name']}: {info['shares']}股 成本{info['cost']}元")
        
elif cmd == "targets":
    print("
🎯 长线目标池:")
    for code, info in TARGETS.items():
        tag = ""
        if info.get("warning"): tag += f" ⚠️{info['warning']}"
        print(f"  {code} {info['name']} [{info['type']}]{tag}")
        
else:
    print(f"
❌ 未知命令: {cmd}")
