#!/usr/bin/env python3
"""
V9午盘套利 - 改进版
用真实数据选股，不是OCR
14:30自动运行，推送可买入标的
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from sina_datasource import SinaRealTimeDataSource
from datetime import datetime

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"
CHAT_ID = "oc_89478fa81425f2e0d0050ca4744ebb5a"

def v9_afternoon_picking():
    """V9午盘选股 - 改进版"""
    tushare = TushareDataSource(TOKEN)
    sina = SinaRealTimeDataSource()
    
    # 获取昨日龙虎榜资金流入股票
    yesterday = tushare.get_trade_date(-1)
    top_list = tushare.get_top_list(yesterday)
    
    if not top_list:
        return None
    
    # 按资金流入排序，取前15
    sorted_list = sorted(top_list, 
                       key=lambda x: float(x.get('l_buy',0))-float(x.get('l_sell',0)), 
                       reverse=True)[:15]
    
    candidates = []
    
    for item in sorted_list:
        code = item.get('ts_code')
        name = item.get('name')
        
        # 获取今日实时价格
        realtime = sina.get_realtime_price(code)
        if not realtime:
            continue
        
        price = realtime['price']
        pct = realtime['pct_chg']
        
        # V9选股条件：涨幅3%-7%
        if 3 <= pct <= 7:
            # 计算从最高回落幅度
            from_high = (price - realtime['high']) / realtime['high'] * 100
            
            candidates.append({
                'name': name,
                'code': code,
                'price': price,
                'pct': pct,
                'from_high': from_high,
                'yesterday_net': (float(item.get('l_buy',0)) - float(item.get('l_sell',0))) / 10000
            })
    
    # 按回落幅度排序（优先选回调多的）
    candidates.sort(key=lambda x: x['from_high'])
    
    return candidates[:5]  # 取前5

def generate_report(candidates):
    """生成推送报告"""
    if not candidates:
        return "📊 V9午盘套利\n时间: 14:30\n\n⏸️ 暂无符合涨幅3%-7%的标的\n\n建议: 今天不操作，等明天早盘机会"
    
    lines = [
        "🌙 V9午盘套利 - 改进版",
        f"时间: {datetime.now().strftime('%H:%M')}",
        "策略: 昨日资金流入+今日涨幅3%-7%",
        "="*60,
        "",
        f"🎯 发现 {len(candidates)} 只候选股：",
        "",
    ]
    
    for i, c in enumerate(candidates, 1):
        lines.extend([
            f"{i}. {c['name']} {c['code']}",
            f"   现价: {c['price']:.2f}元 (涨幅{c['pct']:.2f}%)",
            f"   从最高回落: {c['from_high']:.2f}%",
            f"   昨日资金: 净买入{c['yesterday_net']:.0f}万",
            f"   建议: 可买入100股，约{c['price']*100:.0f}元",
            f"   止损: {c['price']*0.97:.2f}元 (-3%)",
            f"   止盈: {c['price']*1.02:.2f}元 (+2%)",
            "",
        ])
    
    lines.extend([
        "="*60,
        "⚠️ 风险提示:",
        "• 隔夜套利，明天高开即卖",
        "• 严格止损-3%，不扛单",
        "• 单票不超过3000元",
    ])
    
    return "\n".join(lines)

if __name__ == "__main__":
    candidates = v9_afternoon_picking()
    report = generate_report(candidates)
    print(report)
    
    # 保存供推送使用
    with open('/Users/chenjian/.openclaw/workspace/stock_monitor_v2/v9_afternoon_report.txt', 'w') as f:
        f.write(report)
    
    print("\n✅ 报告已生成")
