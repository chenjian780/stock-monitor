#!/usr/bin/env python3
"""
综合评分扫描器 - 多维度选股
每天9:15运行，筛选Top50进入关注池
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from datetime import datetime, timedelta
import json
import os

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"
CACHE_FILE = "/Users/chenjian/.openclaw/workspace/stock_monitor_v2/stock_cache.json"
WATCHLIST_FILE = "/Users/chenjian/.openclaw/workspace/stock_monitor_v2/daily_watchlist.json"

class ComprehensiveScanner:
    """综合评分扫描器"""
    
    def __init__(self):
        self.tushare = TushareDataSource(TOKEN)
        self.stock_list = None
        self.daily_data = None
        self.basic_data = None
    
    def load_stock_cache(self):
        """加载股票缓存，如果不存在则更新"""
        if os.path.exists(CACHE_FILE):
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                cache = json.load(f)
                # 检查缓存是否今天更新过
                if cache.get('date') == datetime.now().strftime('%Y%m%d'):
                    print(f"使用缓存股票列表 ({len(cache['stocks'])} 只)")
                    return cache['stocks']
        
        # 更新缓存
        return self.update_stock_cache()
    
    def update_stock_cache(self):
        """更新股票缓存"""
        print("更新股票列表缓存...")
        stocks = self.tushare.get_stock_basic()
        
        # 过滤ST、退市
        filtered = [
            s for s in stocks 
            if not s.get('name', '').startswith('*ST')
            and not s.get('name', '').startswith('ST')
            and not s.get('name', '').startswith('退')
        ]
        
        # 保存缓存
        cache = {
            'date': datetime.now().strftime('%Y%m%d'),
            'stocks': filtered
        }
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache, f, ensure_ascii=False)
        
        print(f"缓存已更新: {len(filtered)} 只股票")
        return filtered
    
    def get_daily_data(self, trade_date=None):
        """获取日线数据"""
        if not trade_date:
            trade_date = self.tushare.get_trade_date(0)
        
        print(f"获取日线数据: {trade_date}")
        self.daily_data = self.tushare.get_daily(trade_date)
        
        # 获取基本面数据（量比、换手率等）
        print(f"获取基本面数据...")
        self.basic_data = self.tushare.get_daily_basic(trade_date)
        
        return self.daily_data
    
    def calculate_score(self, stock):
        """计算综合评分（0-100分）- 融合17本投资经典理念"""
        score = 0
        details = []
        
        ts_code = stock.get('ts_code')
        name = stock.get('name', 'Unknown')
        
        # 查找日线数据
        daily = next((d for d in self.daily_data if d.get('ts_code') == ts_code), None)
        if not daily:
            return 0, []
        
        # 查找基本面数据
        basic = next((b for b in self.basic_data if b.get('ts_code') == ts_code), None)
        
        try:
            close = float(daily.get('close', 0))
            pct_chg = float(daily.get('pct_chg', 0))
            vol = float(daily.get('vol', 0))
            amount = float(daily.get('amount', 0))
            pre_close = float(daily.get('pre_close', 0))
            high = float(daily.get('high', 0))
            low = float(daily.get('low', 0))
            
            # ========== 1. 趋势强度维度 (25分) ==========
            # 《股票大作手回忆录》- 顺势而为
            if pct_chg >= 9.5:  # 涨停，强势确认
                score += 25
                details.append("涨停确认趋势(+25)")
            elif pct_chg >= 7:
                score += 20
                details.append(f"强势上涨{pct_chg:.1f}%(+20)")
            elif pct_chg >= 5:
                score += 15
                details.append(f"明显上涨{pct_chg:.1f}%(+15)")
            elif pct_chg >= 3:
                score += 10
                details.append(f"温和上涨{pct_chg:.1f}%(+10)")
            
            # 盘中振幅加分 - 《日本蜡烛图技术》
            amplitude = (high - low) / pre_close * 100 if pre_close > 0 else 0
            if amplitude > 7:  # 大幅波动，资金活跃
                score += 5
                details.append(f"振幅{amplitude:.1f}%(+5)")
            
            # ========== 2. 量价关系维度 (20分) ==========
            # 《量价分析》- 量价配合
            if basic:
                volume_ratio = float(basic.get('volume_ratio', 0))
                if volume_ratio >= 3:  # 放量明显
                    score += 10
                    details.append(f"放量突破量比{volume_ratio:.1f}(+10)")
                elif volume_ratio >= 1.5:
                    score += 5
                    details.append(f"温和放量量比{volume_ratio:.1f}(+5)")
                elif volume_ratio < 0.8:  # 缩量上涨，警惕
                    score -= 5
                    details.append(f"缩量上涨(-5)")
            
            # 成交额 - 《笑傲股市》CANSLIM
            if amount > 200000:  # 成交>2亿，机构参与
                score += 10
                details.append(f"机构参与{amount/10000:.0f}万(+10)")
            elif amount > 100000:
                score += 5
                details.append(f"成交活跃{amount/10000:.0f}万(+5)")
            elif amount < 10000:  # 成交太少，流动性差
                score -= 5
                details.append(f"流动性差(-5)")
            
            # ========== 3. 位置与估值维度 (20分) ==========
            # 《聪明的投资者》- 安全边际
            if 10 <= close <= 50:  # 理想价格区间，兼顾流动性和弹性
                score += 12
                details.append(f"价格适中{close:.1f}元(+12)")
            elif 5 <= close < 10:
                score += 10
                details.append(f"低价潜力{close:.1f}元(+10)")
            elif close > 100:  # 高价股，弹性不足
                score -= 10
                details.append(f"高价股弹性不足(-10)")
            elif close < 3:  # 超低价，可能有风险
                score -= 5
                details.append(f"超低价风险(-5)")
            
            # PE估值 - 《证券分析》
            if basic:
                pe = float(basic.get('pe_ttm', 999))
                if 0 < pe < 30:  # 低估值
                    score += 8
                    details.append(f"低估值PE{pe:.1f}(+8)")
                elif 30 <= pe < 60:
                    score += 3
                    details.append(f"合理估值PE{pe:.1f}(+3)")
                elif pe > 200 or pe < 0:  # 亏损或高估值
                    score -= 5
                    details.append(f"高估值风险(-5)")
            
            # ========== 4. 股性活跃度维度 (20分) ==========
            # 《股票大作手操盘术》- 只交易活跃股
            
            # 涨停基因
            if pct_chg >= 9.5:
                score += 10
                details.append("涨停基因强(+10)")
            
            # 换手率 - 活跃度指标
            if basic:
                turnover = float(basic.get('turnover_rate', 0))
                if turnover >= 10:  # 高换手
                    score += 10
                    details.append(f"高换手{turnover:.1f}%(+10)")
                elif turnover >= 5:
                    score += 5
                    details.append(f"活跃换手{turnover:.1f}%(+5)")
                elif turnover < 1:  # 不活跃
                    score -= 5
                    details.append(f"不活跃(-5)")
            
            # ========== 5. 市场环境维度 (15分) ==========
            # 《金融炼金术》- 考虑市场环境
            
            # 行业热度 - 板块效应
            industry = stock.get('industry', '')
            hot_industries = ['半导体', '芯片', '人工智能', 'AI', '新能源', '光伏', '储能', 
                            '医药', '创新药', '机器人', '自动化', '军工', '航天']
            if any(hot in industry for hot in hot_industries):
                score += 8
                details.append(f"热点行业{industry}(+8)")
            
            # 市场偏好 - 小市值弹性
            if basic:
                total_mv = float(basic.get('total_mv', 0))  # 总市值万元
                if 500000 <= total_mv <= 2000000:  # 50-200亿，理想市值
                    score += 7
                    details.append(f"理想市值{total_mv/10000:.0f}亿(+7)")
                elif total_mv < 500000:  # 小市值，高风险高收益
                    score += 3
                    details.append(f"小市值{total_mv/10000:.0f}亿(+3)")
                elif total_mv > 5000000:  # 大市值，弹性不足
                    score -= 5
                    details.append(f"大市值弹性不足(-5)")
            
            # ========== 风险控制扣分项 ==========
            # 《海龟交易法则》- 严格风控
            
            # 排除ST（已在缓存时过滤，这里双重保险）
            if name.startswith('*ST') or name.startswith('ST'):
                return 0, ["ST股排除"]
            
            # 高开低走（假突破）
            if pct_chg > 5 and close < high * 0.97:  # 从高点回落3%
                score -= 5
                details.append("冲高回落(-5)")
            
            # 一字板（无法买入）
            if pct_chg >= 9.5 and low == high == close:
                score -= 10
                details.append("一字板无法买入(-10)")
            
        except Exception as e:
            pass
        
        return max(0, min(score, 100)), details
    
    def scan_and_score(self, min_score=30):
        """扫描并评分"""
        print("\n" + "="*70)
        print(f"🦅 综合评分扫描 {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("="*70)
        
        # 加载股票列表（从缓存）
        stocks = self.load_stock_cache()
        
        # 获取日线数据
        self.get_daily_data()
        
        if not self.daily_data:
            print("获取数据失败")
            return []
        
        print(f"\n开始评分（共{len(stocks)}只股票）...")
        
        # 计算评分
        scored_stocks = []
        for i, stock in enumerate(stocks):
            if i % 1000 == 0:
                print(f"  已处理 {i}/{len(stocks)}...")
            
            score, details = self.calculate_score(stock)
            
            if score >= min_score:
                # 获取价格信息
                daily = next((d for d in self.daily_data if d.get('ts_code') == stock.get('ts_code')), {})
                
                scored_stocks.append({
                    'ts_code': stock.get('ts_code'),
                    'name': stock.get('name'),
                    'industry': stock.get('industry'),
                    'score': score,
                    'details': details,
                    'close': float(daily.get('close', 0)),
                    'pct_chg': float(daily.get('pct_chg', 0)),
                    'amount': float(daily.get('amount', 0))
                })
        
        # 按评分排序
        scored_stocks.sort(key=lambda x: x['score'], reverse=True)
        
        return scored_stocks
    
    def save_watchlist(self, stocks, limit=50):
        """保存关注池"""
        watchlist = stocks[:limit]
        
        data = {
            'date': datetime.now().strftime('%Y%m%d'),
            'count': len(watchlist),
            'stocks': watchlist
        }
        
        with open(WATCHLIST_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"\n关注池已保存: {len(watchlist)} 只股票")
        return watchlist
    
    def print_results(self, stocks, limit=30):
        """打印结果"""
        print(f"\n📊 Top {min(limit, len(stocks))} 股票：")
        print("-"*70)
        
        for i, s in enumerate(stocks[:limit], 1):
            emoji = "🔥" if s['score'] >= 80 else "📈" if s['score'] >= 60 else "⭐"
            print(f"{i:2d}. {emoji} {s['name']}({s['ts_code']}): "
                  f"{s['close']:.2f}元 (+{s['pct_chg']:.2f}%) "
                  f"评分:{s['score']:.0f}")
            print(f"    {' | '.join(s['details'][:3])}")  # 只显示前3个得分点
        
        print("-"*70)
        print(f"总计：{len(stocks)} 只达标（评分≥30）")

def main():
    """主函数"""
    scanner = ComprehensiveScanner()
    
    # 扫描并评分
    scored_stocks = scanner.scan_and_score(min_score=30)
    
    # 打印结果
    scanner.print_results(scored_stocks, limit=30)
    
    # 保存关注池（Top50）
    watchlist = scanner.save_watchlist(scored_stocks, limit=50)
    
    print("\n" + "="*70)
    print("扫描完成！关注池已更新。")
    print(f"明天将实时监控这{len(watchlist)}只股票。")

if __name__ == '__main__':
    main()
