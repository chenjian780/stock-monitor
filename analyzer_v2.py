#!/usr/bin/env python3
"""
升级版股票分析 - 均线+趋势+评分
明早直接可用
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from sina_datasource import SinaRealTimeDataSource
from datetime import datetime
import statistics

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

class StockAnalyzerV2:
    """股票分析器V2 - 增加技术分析"""
    
    def __init__(self):
        self.tushare = TushareDataSource(TOKEN)
        self.sina = SinaRealTimeDataSource()
    
    def get_ma(self, closes, period):
        """计算均线"""
        if len(closes) < period:
            return None
        return statistics.mean(closes[-period:])
    
    def analyze(self, ts_code, name):
        """完整分析一只票"""
        # 获取历史数据
        data = self.tushare._call_api('daily', params={
            'ts_code': ts_code,
            'start_date': '20260301',
            'end_date': '20260409'
        })
        
        # 获取实时价格（带重试）
        realtime = None
        for _ in range(3):  # 重试3次
            realtime = self.sina.get_realtime_price(ts_code)
            if realtime and realtime['price'] > 0:
                break
        
        # 数据校验
        if not data:
            return None
        if not realtime or realtime['price'] <= 0:
            # 使用昨日收盘价作为fallback
            if data:
                last_close = float(data[-1]['close'])
                realtime = {
                    'price': last_close,
                    'pct_chg': 0.0,
                    'pre_close': last_close
                }
            else:
                return None
        
        closes = [float(d['close']) for d in data]
        
        # 使用实时价格或昨日收盘价
        current = realtime['price'] if realtime['price'] > 0 else float(data[-1]['close'])
        pre_close = realtime.get('pre_close', float(data[-1]['close']))
        pct_chg = realtime.get('pct_chg', 0.0) if realtime['price'] > 0 else 0.0
        
        closes.append(current)
        volumes = [float(d['vol']) for d in data]
        
        # 计算均线
        ma5 = self.get_ma(closes, 5)
        ma10 = self.get_ma(closes, 10)
        ma20 = self.get_ma(closes, 20)
        
        # 趋势评分 (0-30分)
        trend_score = 0
        trend_desc = []
        if current > ma5:
            trend_score += 10
            trend_desc.append("站上MA5")
        if ma5 and ma10 and ma5 > ma10:
            trend_score += 10
            trend_desc.append("MA5上穿MA10")
        if ma10 and ma20 and ma10 > ma20:
            trend_score += 10
            trend_desc.append("多头排列")
        
        # 成交量评分 (0-20分)
        vol_score = 0
        vol_ma5 = self.get_ma(volumes, 5)
        if vol_ma5 and volumes[-1] > vol_ma5 * 1.2:
            vol_score = 15
            vol_desc = "放量"
        elif vol_ma5 and volumes[-1] < vol_ma5 * 0.8:
            vol_score = 5
            vol_desc = "缩量"
        else:
            vol_score = 10
            vol_desc = "正常"
        
        # 涨跌评分 (0-20分)
        price_score = 0
        if 0 < pct_chg < 3:
            price_score = 20
            price_desc = "温和上涨"
        elif 3 <= pct_chg < 5:
            price_score = 15
            price_desc = "涨幅适中"
        elif pct_chg >= 5:
            price_score = 5
            price_desc = "涨幅过大"
        elif -3 < pct_chg <= 0:
            price_score = 18
            price_desc = "微跌可买"
        else:
            price_score = 10
            price_desc = "跌幅较大"
        
        # 综合评分
        total_score = trend_score + vol_score + price_score
        
        return {
            'name': name,
            'code': ts_code,
            'price': current,
            'pct_chg': pct_chg,
            'ma5': ma5,
            'ma10': ma10,
            'ma20': ma20,
            'trend_score': trend_score,
            'trend_desc': trend_desc,
            'vol_score': vol_score,
            'vol_desc': vol_desc,
            'price_score': price_score,
            'price_desc': price_desc,
            'total_score': total_score
        }
    
    def print_report(self, result):
        """打印分析报告"""
        if not result:
            print("分析失败")
            return
        
        print(f"\n{'='*60}")
        print(f"📊 {result['name']} {result['code']}")
        print(f"{'='*60}")
        print(f"现价: {result['price']:.2f}元 ({result['pct_chg']:+.2f}%)")
        print(f"\n均线:")
        print(f"  MA5:  {result['ma5']:.2f}元")
        print(f"  MA10: {result['ma10']:.2f}元")
        print(f"  MA20: {result['ma20']:.2f}元" if result['ma20'] else "  MA20: 数据不足")
        print(f"\n评分:")
        print(f"  趋势: {result['trend_score']}/30分 - {', '.join(result['trend_desc']) if result['trend_desc'] else '趋势不明'}")
        print(f"  量能: {result['vol_score']}/20分 - {result['vol_desc']}")
        print(f"  价格: {result['price_score']}/20分 - {result['price_desc']}")
        print(f"\n综合评分: {result['total_score']}/70分")
        
        if result['total_score'] >= 50:
            print("🟢 建议: 买入")
        elif result['total_score'] >= 35:
            print("🟡 建议: 观察")
        else:
            print("🔴 建议: 观望")
        
        print(f"{'='*60}")

if __name__ == "__main__":
    analyzer = StockAnalyzerV2()
    
    # 分析持仓和今日买入的标的
    stocks = [
        ("600026.SH", "中远海能"),
        ("601872.SH", "招商轮船"),
        ("000001.SZ", "平安银行"),
        ("601318.SH", "中国平安"),
    ]
    
    print(f"\n{'='*60}")
    print(f"🦅 早盘分析报告 {datetime.now().strftime('%H:%M:%S')}")
    print(f"{'='*60}")
    
    for code, name in stocks:
        result = analyzer.analyze(code, name)
        analyzer.print_report(result)
    
    print("\n✅ 分析完成！")
