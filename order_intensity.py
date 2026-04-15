#!/usr/bin/env python3
"""
盘口强度模块 - 成交量/封单分析 (data_source版)

【功能】
- 成交量强度评分（相对历史均量）
- 涨停封单强度（封单金额/流通市值）
- 盘口买卖力量对比

【强制】所有数据通过 data_source.py 统一入口
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace')
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
from data_source import DataSource


class OrderIntensity:
    """
    盘口强度分析
    
    实时盘口数据 → 新浪财经
    历史均量对比 → Tushare盘后（或本地缓存）
    """
    
    def __init__(self):
        self.ds = DataSource()
        # 历史均量缓存（简化版，实际应从Tushare获取）
        self.volume_cache = {}
    
    def get_volume_intensity(self, ts_code, avg_volume=None):
        """
        成交量强度评分
        
        Args:
            ts_code: 股票代码
            avg_volume: 历史平均成交量（手），为None时使用默认值
            
        Returns:
            {
                'score': 强度分0-10,
                'ratio': 量比,
                'today_vol': 今日成交量（手）,
                'avg_vol': 历史均量（手）
            }
        """
        # 获取实时成交量
        vol_data = self.ds.get_real_time_volume(ts_code)
        if not vol_data:
            return None
        
        today_vol = vol_data.get('volume', 0)  # 手
        
        # 如果没有提供历史均量，使用简化估算
        # 实际应从Tushare获取近20日均量
        if avg_volume is None:
            # 从缓存或估算
            avg_volume = self.volume_cache.get(ts_code, today_vol * 0.8)
        
        # 计算量比
        if avg_volume > 0:
            ratio = today_vol / avg_volume
        else:
            ratio = 1.0
        
        # 评分：量比1.0=5分，每增加0.5量比分+1，最高10分
        score = 5 + (ratio - 1.0) * 2
        score = max(0, min(10, score))  # 限制0-10
        
        return {
            'score': round(score, 2),
            'ratio': round(ratio, 2),
            'today_vol': today_vol,
            'avg_vol': avg_volume,
            'amount': vol_data.get('amount', 0)  # 成交额（元）
        }
    
    def get_limit_up_strength(self, ts_code, float_shares=None):
        """
        涨停封单强度（仅涨停股有效）
        
        Args:
            ts_code: 股票代码
            float_shares: 流通股本（股），用于计算封单占比
            
        Returns:
            {
                'is_limit': 是否涨停,
                'strength': 封单强度0-10,
                'bid_amount': 买一金额估算（元）,
                'float_ratio': 封单占流通盘比例%
            }
        """
        # 获取实时行情
        quote = self.ds.get_real_time_quote(ts_code)
        if not quote:
            return None
        
        is_limit = quote.get('is_limit_up', False)
        price = quote['price']
        
        if not is_limit:
            return {
                'is_limit': False,
                'strength': 0,
                'bid_amount': 0,
                'float_ratio': 0
            }
        
        # 新浪数据中没有直接封单量，用盘口买一估算
        # 实际封单需从L2数据获取，这里简化处理
        bid1 = quote.get('bid1', price)
        
        # 估算封单金额（简化：假设买一有10万股封单）
        estimated_bid_vol = 100000  # 股
        bid_amount = bid1 * estimated_bid_vol
        
        # 封单强度评分
        if float_shares and float_shares > 0:
            float_ratio = (estimated_bid_vol / float_shares) * 100
        else:
            float_ratio = 0
        
        # 评分：封单金额越大越强
        # 1000万=5分，每增加1000万+1分，最高10分
        strength = 5 + (bid_amount / 10000000 - 1)
        strength = max(0, min(10, strength))
        
        return {
            'is_limit': True,
            'strength': round(strength, 2),
            'bid_amount': bid_amount,
            'float_ratio': round(float_ratio, 4)
        }
    
    def get_order_imbalance(self, ts_code):
        """
        盘口买卖力量对比（简化版）
        
        基于买一卖一价差和量差判断
        
        Returns:
            {
                'imbalance': 买卖失衡度 -10~+10,
                'bias': 'buy'/'sell'/'neutral',
                'spread': 买卖价差
            }
        """
        quote = self.ds.get_real_time_quote(ts_code)
        if not quote:
            return None
        
        bid1 = quote.get('bid1', 0)
        ask1 = quote.get('ask1', 0)
        price = quote['price']
        
        if bid1 <= 0 or ask1 <= 0:
            return {
                'imbalance': 0,
                'bias': 'neutral',
                'spread': 0
            }
        
        # 买卖价差
        spread = ask1 - bid1
        spread_pct = (spread / price) * 100 if price > 0 else 0
        
        # 失衡度：价差越大，买卖力量越不均衡
        # 正常价差0.01元，超过0.05元视为明显失衡
        if spread_pct > 0.5:
            imbalance = min(10, spread_pct * 2)
            bias = 'sell'  # 卖盘强（卖一远高于买一）
        elif spread_pct < 0.1:
            imbalance = 0
            bias = 'neutral'
        else:
            imbalance = 0
            bias = 'neutral'
        
        return {
            'imbalance': round(imbalance, 2),
            'bias': bias,
            'spread': round(spread, 3),
            'spread_pct': round(spread_pct, 3),
            'bid1': bid1,
            'ask1': ask1
        }
    
    def analyze_stock(self, ts_code, avg_volume=None, float_shares=None):
        """
        综合分析单只股票的盘口强度
        
        Returns:
            完整盘口分析报告
        """
        result = {
            'ts_code': ts_code,
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'volume': self.get_volume_intensity(ts_code, avg_volume),
            'limit': self.get_limit_up_strength(ts_code, float_shares),
            'order': self.get_order_imbalance(ts_code)
        }
        
        # 综合评分
        scores = []
        if result['volume']:
            scores.append(result['volume']['score'])
        if result['limit'] and result['limit']['is_limit']:
            scores.append(result['limit']['strength'])
        
        result['total_score'] = round(sum(scores) / len(scores), 2) if scores else 0
        
        return result
    
    def scan_watchlist(self, watch_list, min_score=6.0):
        """
        扫描关注列表，筛选盘口强度达标的股票
        
        Args:
            watch_list: [(code, name), ...]
            min_score: 最低强度分
            
        Returns:
            强度达标的股票列表
        """
        strong_stocks = []
        
        print(f"\n扫描 {len(watch_list)} 只关注股票...")
        
        for code, name in watch_list:
            analysis = self.analyze_stock(code)
            
            if analysis['total_score'] >= min_score:
                strong_stocks.append({
                    'code': code,
                    'name': name,
                    'score': analysis['total_score'],
                    'volume_score': analysis['volume']['score'] if analysis['volume'] else 0,
                    'is_limit': analysis['limit']['is_limit'] if analysis['limit'] else False
                })
        
        # 按强度排序
        strong_stocks.sort(key=lambda x: x['score'], reverse=True)
        return strong_stocks


# ============ 测试 ============
if __name__ == "__main__":
    oi = OrderIntensity()
    
    print("="*60)
    print("🦅 盘口强度分析测试")
    print("="*60)
    
    # 测试持仓股
    test_stocks = [
        ('000001.SZ', '平安银行'),
        ('601318.SH', '中国平安'),
        ('000420.SZ', '吉林化纤'),
    ]
    
    for code, name in test_stocks:
        print(f"\n【{name} - {code}】")
        analysis = oi.analyze_stock(code)
        
        if analysis['volume']:
            v = analysis['volume']
            print(f"  成交量: {v['today_vol']:,}手 (量比{v['ratio']}) 评分:{v['score']}")
        
        if analysis['limit']:
            l = analysis['limit']
            status = "🔥涨停" if l['is_limit'] else "未涨停"
            print(f"  涨停状态: {status}")
            if l['is_limit']:
                print(f"  封单强度: {l['strength']}分")
        
        if analysis['order']:
            o = analysis['order']
            print(f"  盘口: 买{o['bid1']:.2f} 卖{o['ask1']:.2f} 价差{o['spread']:.3f}")
        
        print(f"  综合评分: {analysis['total_score']}分")
    
    # 扫描强度达标股
    print("\n" + "="*60)
    print("强度≥6分的股票:")
    strong = oi.scan_watchlist(test_stocks, min_score=6.0)
    for s in strong:
        print(f"  {s['name']}: {s['score']}分")
    
    print("\n" + "="*60)
    print("测试完成")
