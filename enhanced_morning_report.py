#!/usr/bin/env python3
"""
增强版早盘推送
整合：持仓分析 + 新闻监控 + 龙虎榜预览
"""
import sys
import os
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
from analyzer_v2 import StockAnalyzerV2
from data_source import TushareDataSource
from news_crawler import NewsAnalyzer

# 配置
TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

# 持仓股票
HOLDINGS = [
    ("000001.SZ", "平安银行"),
    ("601318.SH", "中国平安"),
    ("000420.SZ", "吉林化纤"),
    ("002408.SZ", "齐翔腾达"),
    ("600744.SH", "华银电力"),
]

# 关注标的
WATCH_LIST = [
    ("601138.SH", "工业富联"),
    ("000333.SZ", "美的集团"),
    ("600519.SH", "贵州茅台"),
    ("688981.SH", "中芯国际"),
]

# 建仓目标监控
TARGET_STOCKS = [
    ("601138.SH", "工业富联", 49.0),
    ("000333.SZ", "美的集团", 75.0),
    ("600519.SH", "贵州茅台", 1500.0),
    ("688981.SH", "中芯国际", 80.0),
]


def get_market_overview():
    """获取市场概况"""
    try:
        ds = TushareDataSource(TOKEN)
        today = ds.get_trade_date(0)
        
        # 获取昨日涨停股今日表现
        yesterday = ds.get_trade_date(-1)
        limit_up_yesterday = ds.get_limit_list(yesterday)
        
        # 获取今日涨停股
        limit_up_today = ds.get_limit_list(today)
        
        return {
            'today': today,
            'yesterday_limit_count': len(limit_up_yesterday),
            'today_limit_count': len(limit_up_today),
            'top_limit_stocks': limit_up_today[:5] if limit_up_today else []
        }
    except Exception as e:
        print(f"获取市场概况失败: {e}")
        return None


def analyze_holdings(analyzer):
    """分析持仓"""
    lines = []
    total_profit = 0
    
    for code, name in HOLDINGS:
        try:
            result = analyzer.analyze(code, name)
            if result and result['price'] > 0:
                emoji = "🟢" if result['pct_chg'] >= 0 else "🔴"
                lines.append(f"{emoji} {name}: {result['price']:.2f}元 ({result['pct_chg']:+.2f}%) 评分:{result['total_score']}")
            else:
                lines.append(f"⏳ {name}: 数据获取中...")
        except Exception as e:
            lines.append(f"❌ {name}: 分析失败")
    
    return lines


def analyze_watchlist(analyzer):
    """分析关注标的"""
    lines = []
    
    for code, name in WATCH_LIST:
        try:
            result = analyzer.analyze(code, name)
            if result and result['price'] > 0:
                emoji = "🟢" if result['pct_chg'] >= 0 else "🔴"
                lines.append(f"{emoji} {name}: {result['price']:.2f}元 ({result['pct_chg']:+.2f}%)")
            else:
                lines.append(f"⏳ {name}: 数据获取中...")
        except Exception as e:
            lines.append(f"❌ {name}: 分析失败")
    
    return lines


def check_targets(analyzer):
    """检查建仓目标"""
    lines = []
    
    for code, name, target_price in TARGET_STOCKS:
        try:
            result = analyzer.analyze(code, name)
            if result and result['price'] > 0:
                current_price = result['price']
                if current_price <= target_price:
                    lines.append(f"🎯 {name}: {current_price:.2f}元 ≤ 目标{target_price}元 ✅ 可建仓！")
                else:
                    gap = ((current_price - target_price) / target_price) * 100
                    lines.append(f"⏳ {name}: {current_price:.2f}元 (距离目标+{gap:.1f}%)")
            else:
                lines.append(f"⏳ {name}: 数据获取中...")
        except Exception as e:
            lines.append(f"❌ {name}: 检查失败")
    
    return lines


def enhanced_morning_report():
    """生成增强版早盘报告"""
    analyzer = StockAnalyzerV2()
    news_analyzer = NewsAnalyzer()
    
    lines = [
        "📊 增强版早盘分析报告",
        f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "="*50,
        ""
    ]
    
    # 1. 市场概况
    lines.extend([
        "📈 市场概况",
        "-"*30
    ])
    market = get_market_overview()
    if market:
        lines.append(f"今日涨停股: {market['today_limit_count']} 只")
        if market['top_limit_stocks']:
            lines.append("涨停前五:")
            for stock in market['top_limit_stocks'][:3]:
                lines.append(f"  • {stock.get('ts_code', '')} {stock.get('name', '')}: +{stock.get('pct_chg', 0):.2f}%")
    else:
        lines.append("市场数据获取中...")
    
    lines.append("")
    
    # 2. 持仓分析
    lines.extend([
        "💼 持仓股票",
        "-"*30
    ])
    lines.extend(analyze_holdings(analyzer))
    lines.append("")
    
    # 3. 建仓目标监控
    lines.extend([
        "🎯 建仓目标监控",
        "-"*30
    ])
    lines.extend(check_targets(analyzer))
    lines.append("")
    
    # 4. 关注标的
    lines.extend([
        "👀 关注标的",
        "-"*30
    ])
    lines.extend(analyze_watchlist(analyzer))
    lines.append("")
    
    # 5. 财经要闻
    lines.extend([
        "📰 财经要闻",
        "-"*30
    ])
    try:
        # 获取持仓相关新闻
        stock_names = [name for _, name in HOLDINGS]
        stock_codes = [code.split('.')[0] for code, _ in HOLDINGS]
        stock_news = news_analyzer.get_stock_news(stock_names, stock_codes)
        
        # 只取新闻部分
        news_lines = stock_news.split('\n')
        for line in news_lines[5:]:  # 跳过标题
            if line.strip() and not line.startswith('='):
                lines.append(line)
                if len([l for l in lines if l.startswith(('1.', '2.', '3.', '4.', '5.'))]) >= 5:
                    break
    except Exception as e:
        lines.append(f"新闻获取失败: {e}")
    
    lines.extend([
        "",
        "="*50,
        "⚠️ 风险提示: 以上建议仅供参考",
        "📌 止损纪律: 长线-15% | 短线-5%~-7%"
    ])
    
    return "\n".join(lines)


if __name__ == "__main__":
    report = enhanced_morning_report()
    print(report)
    
    # 保存到文件
    output_file = '/Users/chenjian/.openclaw/workspace/stock_monitor_v2/enhanced_morning_report.txt'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n✅ 报告已保存到 {output_file}")
