#!/usr/bin/env python3
"""
收盘复盘报告 - 基于截图数据
不自动读取，等待用户发送截图后更新
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
import json
import os

# 持仓数据文件 - 由截图更新
HOLDINGS_FILE = "/Users/chenjian/.openclaw/workspace/stock_monitor_v2/holdings_from_screenshot.json"

def load_holdings():
    """加载截图同步的持仓数据"""
    if os.path.exists(HOLDINGS_FILE):
        with open(HOLDINGS_FILE, 'r') as f:
            return json.load(f)
    return []

def save_holdings(holdings):
    """保存持仓数据"""
    with open(HOLDINGS_FILE, 'w') as f:
        json.dump(holdings, f, ensure_ascii=False, indent=2)

def update_holdings_from_screenshot(holdings_data):
    """
    从截图数据更新持仓
    holdings_data格式: [
        {"name": "平安银行", "code": "000001.SZ", "shares": 100, "cost": 11.05, "price": 11.17},
        ...
    ]
    """
    save_holdings(holdings_data)
    return f"✅ 持仓数据已更新: {len(holdings_data)} 只"

def generate_close_report():
    """生成收盘复盘 - 仅基于截图数据"""
    
    holdings = load_holdings()
    
    if not holdings:
        return "❌ 无持仓数据，请发送截图更新"
    
    today = datetime.now().strftime('%Y%m%d')
    
    lines = [
        "📊 猎鹰10阶收盘推送",
        f"【数据来源】：{today[:4]}年{today[4:6]}月{today[6:]}日 你发送的截图",
        "",
        "💼 今日持仓表现",
    ]
    
    total_pnl = 0
    
    for h in holdings:
        name = h.get('name', '')
        price = h.get('price', 0)
        cost = h.get('cost', 0)
        shares = h.get('shares', 0)
        
        pnl = (price - cost) * shares
        pnl_pct = (price - cost) / cost * 100 if cost > 0 else 0
        total_pnl += pnl
        
        lines.append(f"{name}：{price:.2f}元（{pnl_pct:+.2f}%） 盈亏：{pnl:+.0f}元")
    
    total_pnl_pct = total_pnl / sum(h.get('cost',0)*h.get('shares',0) for h in holdings) * 100 if holdings else 0
    
    lines.extend([
        "",
        f"📈 今日总盈亏：{total_pnl:+.0f}元（{total_pnl_pct:+.2f}%）",
        "",
        "📋 明日计划",
    ])
    
    # 检查是否有接近止损的
    for h in holdings:
        price = h.get('price', 0)
        cost = h.get('cost', 0)
        pnl_pct = (price - cost) / cost * 100 if cost > 0 else 0
        
        if pnl_pct <= -5:
            stop_price = cost * 0.93
            lines.append(f"• 监控{h.get('name')}止损（止损位：{stop_price:.2f}元）")
    
    lines.extend([
        "• 关注首板股2连板机会",
        "• 14:30 V9尾盘选股",
    ])
    
    return "\n".join(lines)

if __name__ == "__main__":
    report = generate_close_report()
    print(report)
