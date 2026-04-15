#!/usr/bin/env python3
"""
整合技能增强版早盘推送
使用 finance-news-briefing + openclaw-search-pro
"""
import sys
import os
import subprocess
import json
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
from analyzer_v2 import StockAnalyzerV2
from data_source import TushareDataSource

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

# 建仓目标监控
TARGET_STOCKS = [
    ("601138.SH", "工业富联", 49.0),
    ("000333.SZ", "美的集团", 75.0),
    ("600519.SH", "贵州茅台", 1500.0),
    ("688981.SH", "中芯国际", 80.0),
]


def get_finance_news_briefing():
    """获取同花顺财经简报"""
    try:
        script_path = '/Users/chenjian/.openclaw/workspace/skills/finance-news-briefing/scripts/pipeline_cli.py'
        result = subprocess.run(
            ['python3', script_path, 'pipeline', '--output', 'json'],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        # 解析 JSON 输出
        for line in result.stdout.split('\n'):
            if line.strip().startswith('{'):
                try:
                    data = json.loads(line)
                    if data.get('success') and data.get('briefing'):
                        return data['briefing']
                except:
                    continue
        
        return None
    except Exception as e:
        print(f"财经简报获取失败: {e}")
        return None


def get_web_search_news():
    """获取网络搜索新闻"""
    try:
        script_path = '/Users/chenjian/.openclaw/workspace/skills/openclaw-search-pro/scripts/multi-search.py'
        result = subprocess.run(
            ['python3', script_path, '今日股市财经要闻 A股', '--limit', '5'],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        # 提取搜索结果
        lines = result.stdout.split('\n')
        news_items = []
        for line in lines:
            if line.strip().startswith(('1.', '2.', '3.', '4.', '5.')):
                news_items.append(line.strip())
        
        return '\n'.join(news_items[:5]) if news_items else None
    except Exception as e:
        print(f"网络搜索失败: {e}")
        return None


def analyze_holdings(analyzer):
    """分析持仓"""
    lines = []
    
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


def skill_enhanced_morning_report():
    """生成技能增强版早盘报告"""
    analyzer = StockAnalyzerV2()
    
    lines = [
        "📊 技能增强版早盘分析报告",
        f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "="*50,
        ""
    ]
    
    # 1. 同花顺财经简报
    lines.extend([
        "📰 同花顺财经简报",
        "-"*30
    ])
    briefing = get_finance_news_briefing()
    if briefing:
        lines.append(briefing)
    else:
        # 备用：网络搜索
        web_news = get_web_search_news()
        if web_news:
            lines.append("[网络搜索财经要闻]")
            lines.append(web_news)
        else:
            lines.append("财经新闻获取中...")
    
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
    
    lines.extend([
        "="*50,
        "⚠️ 风险提示: 以上建议仅供参考",
        "📌 止损纪律: 长线-15% | 短线-5%~-7%"
    ])
    
    return "\n".join(lines)


if __name__ == "__main__":
    report = skill_enhanced_morning_report()
    print(report)
    
    # 保存到文件
    output_file = '/Users/chenjian/.openclaw/workspace/stock_monitor_v2/skill_enhanced_report.txt'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n✅ 报告已保存到 {output_file}")
