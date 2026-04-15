#!/usr/bin/env python3
"""
全市场扫描脚本 - 使用Tushare Pro A股日线RT权限
扫描沪深5000+股票，筛选强势股
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from datetime import datetime, timedelta
import time

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

class MarketScanner:
    """全市场扫描器"""
    
    def __init__(self):
        self.tushare = TushareDataSource(TOKEN)
        self.stock_list = None
    
    def get_all_stocks(self):
        """获取全市场股票列表"""
        if self.stock_list:
            return self.stock_list
        
        print("正在获取全市场股票列表...")
        stocks = self.tushare.get_stock_basic()
        
        # 过滤：只保留正常上市的股票，排除ST、退市等
        self.stock_list = [
            s for s in stocks 
            if not s.get('name', '').startswith('*ST')  # 排除ST
            and not s.get('name', '').startswith('ST')   # 排除ST
            and not s.get('name', '').startswith('退')    # 排除退市
        ]
        
        print(f"获取到 {len(self.stock_list)} 只正常上市股票")
        return self.stock_list
    
    def get_daily_data(self, trade_date=None):
        """获取当日全市场日线数据"""
        if not trade_date:
            trade_date = self.tushare.get_trade_date(0)
        
        print(f"正在获取 {trade_date} 全市场日线数据...")
        
        # 使用A股日线RT权限获取实时数据
        daily_data = self.tushare._call_api(
            'daily',
            params={'trade_date': trade_date},
            fields='ts_code,open,high,low,close,pre_close,change,pct_chg,vol,amount'
        )
        
        if daily_data:
            print(f"获取到 {len(daily_data)} 条日线数据")
            return daily_data
        else:
            print("获取日线数据失败")
            return []
    
    def scan_hot_stocks(self, min_pct=3.0, max_price=100.0):
        """
        扫描强势股
        条件：涨幅>min_pct，股价<max_price
        """
        print(f"\n🔥 扫描强势股（涨幅>{min_pct}%，股价<{max_price}元）")
        print("="*70)
        
        # 获取股票列表和日线数据
        stocks = self.get_all_stocks()
        daily_data = self.get_daily_data()
        
        if not daily_data:
            print("没有数据，跳过扫描")
            return []
        
        # 构建股票名称映射
        stock_names = {s['ts_code']: s['name'] for s in stocks}
        
        # 筛选强势股
        hot_stocks = []
        for d in daily_data:
            try:
                ts_code = d.get('ts_code')
                name = stock_names.get(ts_code, 'Unknown')
                close = float(d.get('close', 0))
                pct_chg = float(d.get('pct_chg', 0))
                vol = float(d.get('vol', 0))
                amount = float(d.get('amount', 0))
                
                # 筛选条件
                if pct_chg >= min_pct and 0 < close <= max_price:
                    hot_stocks.append({
                        'ts_code': ts_code,
                        'name': name,
                        'close': close,
                        'pct_chg': pct_chg,
                        'vol': vol,
                        'amount': amount
                    })
            except:
                continue
        
        # 按涨幅排序
        hot_stocks.sort(key=lambda x: x['pct_chg'], reverse=True)
        
        return hot_stocks
    
    def print_results(self, hot_stocks, limit=20):
        """打印扫描结果"""
        if not hot_stocks:
            print("没有找到符合条件的股票")
            return
        
        print(f"\n📊 扫描结果（Top {min(limit, len(hot_stocks))}）：")
        print("-"*70)
        
        for i, s in enumerate(hot_stocks[:limit], 1):
            emoji = "🔥" if s['pct_chg'] >= 9.5 else "📈" if s['pct_chg'] >= 5 else "⬆️"
            print(f"{i:2d}. {emoji} {s['name']}({s['ts_code']}): "
                  f"{s['close']:.2f}元 (+{s['pct_chg']:.2f}%)")
        
        print("-"*70)
        print(f"总计：{len(hot_stocks)} 只强势股")
        
        # 分类统计
        limit_up = len([s for s in hot_stocks if s['pct_chg'] >= 9.5])
        strong = len([s for s in hot_stocks if 5 <= s['pct_chg'] < 9.5])
        moderate = len([s for s in hot_stocks if 3 <= s['pct_chg'] < 5])
        
        print(f"\n分类统计：")
        print(f"  🔥 涨停（≥9.5%）：{limit_up} 只")
        print(f"  📈 强势（5-9.5%）：{strong} 只")
        print(f"  ⬆️ 温和（3-5%）：{moderate} 只")

def main():
    """主函数"""
    print("="*70)
    print(f"🦅 全市场扫描器 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("="*70)
    
    scanner = MarketScanner()
    
    # 扫描强势股（涨幅>3%，股价<100元）
    hot_stocks = scanner.scan_hot_stocks(min_pct=3.0, max_price=100.0)
    
    # 打印结果
    scanner.print_results(hot_stocks, limit=30)
    
    print("\n" + "="*70)
    print("扫描完成！")

if __name__ == '__main__':
    main()
