#!/usr/bin/env python3
"""
技术分析完整版 - 增加MACD和支撑压力
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from sina_datasource import SinaRealTimeDataSource
import statistics
import talib
import numpy as np

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

class TechnicalAnalysis:
    """完整技术分析"""
    
    def __init__(self):
        self.tushare = TushareDataSource(TOKEN)
        self.sina = SinaRealTimeDataSource()
    
    def analyze(self, ts_code, name):
        """完整技术分析"""
        # 获取历史数据
        data = self.tushare._call_api('daily', params={
            'ts_code': ts_code,
            'start_date': '20260201',
            'end_date': '20260408'
        })
        
        realtime = self.sina.get_realtime_price(ts_code)
        
        if not data or len(data) < 30:
            return None
        
        # 准备数据
        closes = np.array([float(d['close']) for d in data])
        highs = np.array([float(d['high']) for d in data])
        lows = np.array([float(d['low']) for d in data])
        volumes = np.array([float(d['vol']) for d in data])
        
        # 加入实时价格（所有数组保持一致）
        if realtime:
            current = realtime['price']
            closes = np.append(closes, current)
            highs = np.append(highs, realtime['high'])
            lows = np.append(lows, realtime['low'])
            volumes = np.append(volumes, realtime['volume'])
        
        # 1. 均线
        ma5 = talib.SMA(closes, timeperiod=5)[-1]
        ma10 = talib.SMA(closes, timeperiod=10)[-1]
        ma20 = talib.SMA(closes, timeperiod=20)[-1]
        
        # 2. MACD
        macd, macdsignal, macdhist = talib.MACD(closes, fastperiod=12, slowperiod=26, signalperiod=9)
        macd_current = macd[-1]
        macd_signal = macdsignal[-1]
        macd_hist = macdhist[-1]
        
        # MACD判断
        if macd_hist > 0 and macd_hist > macdhist[-2] if len(macdhist) > 1 else False:
            macd_trend = "红柱放大，强势"
        elif macd_hist > 0:
            macd_trend = "红柱缩小，警惕"
        elif macd_hist < 0 and macd_hist < macdhist[-2] if len(macdhist) > 1 else False:
            macd_trend = "绿柱放大，弱势"
        else:
            macd_trend = "绿柱缩小，可能反弹"
        
        # 3. KDJ
        k, d = talib.STOCH(highs, lows, closes, fastk_period=9, slowk_period=3, slowd_period=3)
        j = 3 * k[-1] - 2 * d[-1]
        
        if j > 80:
            kdj_status = "超买区，注意回调"
        elif j < 20:
            kdj_status = "超卖区，可能反弹"
        else:
            kdj_status = "正常区间"
        
        # 4. 支撑压力位（近期高低点）
        recent_highs = highs[-20:]
        recent_lows = lows[-20:]
        resistance = np.max(recent_highs)
        support = np.min(recent_lows)
        
        # 5. 成交量
        vol_ma5 = np.mean(volumes[-5:])
        current_vol = volumes[-1]
        vol_ratio = current_vol / vol_ma5 if vol_ma5 > 0 else 1
        
        return {
            'name': name,
            'code': ts_code,
            'price': current if realtime else closes[-1],
            'ma5': ma5,
            'ma10': ma10,
            'ma20': ma20,
            'macd': macd_current,
            'macd_signal': macd_signal,
            'macd_hist': macd_hist,
            'macd_trend': macd_trend,
            'k': k[-1],
            'd': d[-1],
            'j': j,
            'kdj_status': kdj_status,
            'support': support,
            'resistance': resistance,
            'vol_ratio': vol_ratio
        }
    
    def print_report(self, result):
        """打印报告"""
        if not result:
            print("分析失败")
            return
        
        print(f"\n{'='*60}")
        print(f"📊 {result['name']} {result['code']} 完整技术分析")
        print(f"{'='*60}")
        print(f"现价: {result['price']:.2f}元")
        
        print(f"\n【均线系统】")
        print(f"  MA5:  {result['ma5']:.2f}元")
        print(f"  MA10: {result['ma10']:.2f}元")
        print(f"  MA20: {result['ma20']:.2f}元")
        
        trend = "多头" if result['price'] > result['ma5'] > result['ma10'] else "震荡" if result['price'] > result['ma5'] else "空头"
        print(f"  趋势: {trend}")
        
        print(f"\n【MACD】")
        print(f"  MACD: {result['macd']:.3f}")
        print(f"  信号: {result['macd_signal']:.3f}")
        print(f"  柱状: {result['macd_hist']:.3f}")
        print(f"  状态: {result['macd_trend']}")
        
        print(f"\n【KDJ】")
        print(f"  K: {result['k']:.2f}")
        print(f"  D: {result['d']:.2f}")
        print(f"  J: {result['j']:.2f}")
        print(f"  状态: {result['kdj_status']}")
        
        print(f"\n【支撑压力】")
        print(f"  支撑位: {result['support']:.2f}元 (近20日最低)")
        print(f"  压力位: {result['resistance']:.2f}元 (近20日最高)")
        print(f"  当前位置: {(result['price']-result['support'])/(result['resistance']-result['support'])*100:.1f}%")
        
        print(f"\n【成交量】")
        print(f"  量比: {result['vol_ratio']:.2f} ({'放量' if result['vol_ratio'] > 1.2 else '缩量' if result['vol_ratio'] < 0.8 else '正常'})")
        
        print(f"{'='*60}")

if __name__ == "__main__":
    analyzer = TechnicalAnalysis()
    
    # 分析持仓
    stocks = [
        ("600026.SH", "中远海能"),
        ("601872.SH", "招商轮船"),
        ("000062.SZ", "深圳华强"),
    ]
    
    for code, name in stocks:
        result = analyzer.analyze(code, name)
        analyzer.print_report(result)
