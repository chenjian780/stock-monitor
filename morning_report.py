#!/usr/bin/env python3
"""
早盘自动推送脚本
9:00自动运行，推送分析结果到飞书
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from analyzer_v2 import StockAnalyzerV2
from data_source import TushareDataSource
from datetime import datetime

# 持仓股票
HOLDINGS = [
    ("000001.SZ", "平安银行"),
    ("601318.SH", "中国平安"),
    ("600026.SH", "中远海能"),
    ("601872.SH", "招商轮船"),
]

# 关注标的
WATCH_LIST = [
    ("600028.SH", "中国石化"),
    ("002493.SZ", "荣盛石化"),
    ("600346.SH", "恒力石化"),
]

def morning_report():
    """生成早盘报告"""
    analyzer = StockAnalyzerV2()
    
    lines = [
        "📊 早盘分析报告",
        f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "="*50,
        "",
        "💼 持仓股票:",
    ]
    
    # 分析持仓
    for code, name in HOLDINGS:
        result = analyzer.analyze(code, name)
        if result:
            emoji = "🟢" if result['total_score'] >= 50 else "🟡" if result['total_score'] >= 35 else "🔴"
            # 价格为0时显示数据获取中
            if result['price'] <= 0:
                lines.append(f"⏳ {name}: 数据获取中...")
            else:
                lines.append(f"{emoji} {name}: {result['price']:.2f}元 ({result['pct_chg']:+.2f}%) 评分:{result['total_score']}")
    
    lines.extend(["", "👀 关注标的:"])
    
    # 分析关注标的
    for code, name in WATCH_LIST:
        result = analyzer.analyze(code, name)
        if result:
            emoji = "🟢" if result['total_score'] >= 50 else "🟡"
            # 价格为0时显示数据获取中
            if result['price'] <= 0:
                lines.append(f"⏳ {name}: 数据获取中...")
            else:
                lines.append(f"{emoji} {name}: {result['price']:.2f}元 ({result['pct_chg']:+.2f}%) 评分:{result['total_score']}")
    
    lines.extend([
        "",
        "="*50,
        "⚠️ 风险提示: 以上建议仅供参考",
    ])
    
    return "\n".join(lines)

if __name__ == "__main__":
    report = morning_report()
    print(report)
    
    # 保存到文件（供飞书推送使用）
    with open('/Users/chenjian/.openclaw/workspace/stock_monitor_v2/morning_report.txt', 'w') as f:
        f.write(report)
    
    print("\n✅ 报告已保存到 morning_report.txt")
