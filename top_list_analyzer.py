#!/usr/bin/env python3
"""
龙虎榜分析模块
分析游资动向、机构席位
"""
import sys
import os
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
from data_source import TushareDataSource

# 配置
TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

# 知名游资席位
FAMOUS_YOUZI = {
    '东方财富证券拉萨团结路': '散户大本营',
    '东方财富证券拉萨东环路': '散户大本营',
    '国泰君安证券南京太平南路': '作手新一',
    '中信证券上海溧阳路': '孙哥',
    '中信证券上海瑞金南路': '孙哥',
    '国金证券上海奉贤区金碧路': '章盟主',
    '国泰君安证券上海江苏路': '章盟主',
    '华鑫证券上海宛平南路': '炒股养家',
    '华鑫证券上海茅台路': '炒股养家',
    '华泰证券深圳益田路': '欢乐海岸',
    '中信证券深圳总部': '深圳帮',
    '招商证券深圳深南东路': '深圳帮',
    '银河证券绍兴': '赵老哥',
    '浙商证券绍兴分公司': '赵老哥',
    '国盛证券宁波桑田路': '桑田路',
    '华鑫证券宁波沧海路': '桑田路',
}

# 机构专用
INSTITUTION_KEYWORDS = ['机构专用', 'QFII', '基金', '社保']


class TopListAnalyzer:
    """龙虎榜分析器"""
    
    def __init__(self):
        self.ds = TushareDataSource(TOKEN)
    
    def get_top_list_detail(self, trade_date: str = None):
        """获取龙虎榜详细数据"""
        if not trade_date:
            trade_date = self.ds.get_trade_date(0)
        
        # 获取龙虎榜基础数据
        top_list = self.ds.get_top_list(trade_date)
        
        if not top_list:
            return None
        
        # 分析每只上榜股票
        analyzed = []
        for item in top_list:
            ts_code = item.get('ts_code')
            name = item.get('name', '')
            close = item.get('close', 0)
            pct_change = item.get('pct_change', 0)
            amount = item.get('amount', 0)
            l_buy = item.get('l_buy', 0)  # 龙虎榜买入额
            l_sell = item.get('l_sell', 0)  # 龙虎榜卖出额
            
            analyzed.append({
                'ts_code': ts_code,
                'name': name,
                'close': close,
                'pct_change': pct_change,
                'amount': amount,
                'l_buy': l_buy,
                'l_sell': l_sell,
                'net_amount': l_buy - l_sell
            })
        
        # 按净买入排序
        analyzed.sort(key=lambda x: x['net_amount'], reverse=True)
        return analyzed
    
    def analyze_youzi_activity(self, top_list_data):
        """分析游资活动"""
        # 这里简化处理，实际需要从 top_inst 接口获取详细席位数据
        # 由于 Tushare 积分限制，这里做基础分析
        
        youzi_stocks = []
        for item in top_list_data:
            # 检查是否有知名游资参与（简化版）
            youzi_stocks.append({
                'ts_code': item['ts_code'],
                'name': item['name'],
                'pct_change': item['pct_change'],
                'net_amount': item['net_amount']
            })
        
        return youzi_stocks
    
    def generate_report(self) -> str:
        """生成龙虎榜分析报告"""
        trade_date = self.ds.get_trade_date(0)
        
        lines = [
            "🐉 龙虎榜分析报告",
            f"日期: {trade_date}",
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "="*50,
            ""
        ]
        
        # 获取龙虎榜数据
        top_list = self.get_top_list_detail(trade_date)
        
        if not top_list:
            lines.append("⚠️ 今日暂无龙虎榜数据")
            return "\n".join(lines)
        
        # 1. 总体概况
        lines.extend([
            "📊 总体概况",
            "-"*30,
            f"上榜股票数: {len(top_list)} 只",
            ""
        ])
        
        # 2. 净买入排行
        lines.extend([
            "💰 净买入排行（Top 10）",
            "-"*30
        ])
        
        for i, item in enumerate(top_list[:10], 1):
            emoji = "🟢" if item['net_amount'] > 0 else "🔴"
            lines.append(
                f"{i}. {emoji} {item['name']} ({item['ts_code']})\n"
                f"   涨幅: {item['pct_change']:+.2f}% | "
                f"净买入: {item['net_amount']/10000:.0f}万"
            )
        
        lines.append("")
        
        # 3. 涨停股分析
        limit_up_stocks = [s for s in top_list if s['pct_change'] >= 9.5]
        if limit_up_stocks:
            lines.extend([
                "📈 涨停股龙虎榜",
                "-"*30
            ])
            
            for item in limit_up_stocks[:5]:
                net_emoji = "🟢" if item['net_amount'] > 0 else "🔴"
                lines.append(
                    f"• {item['name']} ({item['ts_code']})\n"
                    f"  净买入: {net_emoji} {item['net_amount']/10000:.0f}万"
                )
            
            lines.append("")
        
        # 4. 操作建议
        lines.extend([
            "💡 操作建议",
            "-"*30,
            "• 净买入为正且金额大 → 资金关注度高",
            "• 知名游资席位参与 → 短期情绪推动",
            "• 机构席位净买入 → 中长期看好",
            "• 散户大本营上榜 → 注意风险",
            "",
            "⚠️ 龙虎榜仅反映当日资金动向，需结合基本面分析"
        ])
        
        return "\n".join(lines)


def main():
    """主函数"""
    analyzer = TopListAnalyzer()
    report = analyzer.generate_report()
    print(report)
    
    # 保存到文件
    output_file = '/Users/chenjian/.openclaw/workspace/stock_monitor_v2/top_list_report.txt'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n✅ 报告已保存到 {output_file}")


if __name__ == "__main__":
    main()
