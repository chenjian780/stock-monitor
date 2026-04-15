#!/usr/bin/env python3
"""
选股策略模块
"""
from typing import List, Dict
from dataclasses import dataclass
from datetime import datetime

@dataclass
class StockSignal:
    """选股信号"""
    ts_code: str
    name: str
    strategy: str  # 'first_limit', 'continuous_limit', 'dragon_tiger'
    score: int  # 0-100
    reason: List[str]
    data: Dict
    
    def to_dict(self) -> Dict:
        return {
            "ts_code": self.ts_code,
            "name": self.name,
            "strategy": self.strategy,
            "score": self.score,
            "reason": self.reason,
            "close": self.data.get("close"),
            "pct_chg": self.data.get("pct_chg"),
            "limit_times": self.data.get("limit_times", 1),
            "amount": self.data.get("amount")
        }


class StockStrategy:
    """选股策略"""
    
    def __init__(self, data_source):
        self.ds = data_source
        self.signals = []
    
    def find_first_limit(self, trade_date: str = None) -> List[StockSignal]:
        """首板策略：首次涨停，封板坚决"""
        signals = []
        limit_list = self.ds.get_limit_list(trade_date)
        
        for item in limit_list:
            limit_times = item.get("limit_times", 0)
            
            # 首板：limit_times=1 或首次涨停
            if limit_times == 1 or limit_times == "1":
                score = 50
                reasons = ["首板涨停"]
                
                # 加分项
                pct_chg = float(item.get("pct_chg", 0))
                if pct_chg >= 9.9:
                    score += 10
                    reasons.append("一字涨停/秒板")
                
                amount = float(item.get("amount", 0))
                if amount > 50000:  # 成交额>5亿
                    score += 10
                    reasons.append("成交额充足")
                
                limit_amount = float(item.get("limit_amount", 0))
                if limit_amount > 1000:  # 封单金额>1000万
                    score += 15
                    reasons.append("封单坚决")
                
                signal = StockSignal(
                    ts_code=item.get("ts_code"),
                    name=item.get("name"),
                    strategy="first_limit",
                    score=min(score, 100),
                    reason=reasons,
                    data=item
                )
                signals.append(signal)
        
        return signals
    
    def find_continuous_limit(self, trade_date: str = None, min_times: int = 2) -> List[StockSignal]:
        """连板策略：连续涨停，龙头气质"""
        signals = []
        limit_list = self.ds.get_limit_list(trade_date)
        
        for item in limit_list:
            limit_times = int(item.get("limit_times", 0))
            
            if limit_times >= min_times:
                score = 60 + (limit_times - 2) * 10  # 基础60分，每多一板+10
                reasons = [f"{limit_times}连板"]
                
                # 加分项
                amount = float(item.get("amount", 0))
                if amount > 30000:
                    score += 10
                    reasons.append("换手充分")
                
                limit_amount = float(item.get("limit_amount", 0))
                if limit_amount > 500:
                    score += 10
                    reasons.append("仍有封单")
                
                signal = StockSignal(
                    ts_code=item.get("ts_code"),
                    name=item.get("name"),
                    strategy="continuous_limit",
                    score=min(score, 100),
                    reason=reasons,
                    data=item
                )
                signals.append(signal)
        
        return signals
    
    def find_dragon_tiger(self, trade_date: str = None) -> List[StockSignal]:
        """龙虎榜策略：机构/游资介入"""
        signals = []
        top_list = self.ds.get_top_list(trade_date)
        
        for item in top_list:
            l_buy = float(item.get("l_buy", 0))
            l_sell = float(item.get("l_sell", 0))
            
            # 买入大于卖出，且买入金额较大
            if l_buy > l_sell and l_buy > 5000:
                score = 55
                reasons = ["龙虎榜净买入"]
                
                net_buy = l_buy - l_sell
                if net_buy > 10000:
                    score += 15
                    reasons.append(f"净买入{net_buy/10000:.1f}万")
                
                pct_change = float(item.get("pct_change", 0))
                if pct_change > 9:
                    score += 10
                    reasons.append("涨停上榜")
                
                signal = StockSignal(
                    ts_code=item.get("ts_code"),
                    name=item.get("name"),
                    strategy="dragon_tiger",
                    score=min(score, 100),
                    reason=reasons,
                    data=item
                )
                signals.append(signal)
        
        return signals
    
    def select_stocks(self, trade_date: str = None, top_n: int = 10) -> List[StockSignal]:
        """综合选股，返回评分最高的标的"""
        all_signals = []
        
        # 执行各策略
        all_signals.extend(self.find_first_limit(trade_date))
        all_signals.extend(self.find_continuous_limit(trade_date))
        all_signals.extend(self.find_dragon_tiger(trade_date))
        
        # 按评分排序
        all_signals.sort(key=lambda x: x.score, reverse=True)
        
        # 去重（同一只股票取最高分）
        seen = {}
        for signal in all_signals:
            if signal.ts_code not in seen:
                seen[signal.ts_code] = signal
        
        unique_signals = list(seen.values())
        unique_signals.sort(key=lambda x: x.score, reverse=True)
        
        return unique_signals[:top_n]


if __name__ == "__main__":
    from data_source import TushareDataSource
    
    TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"
    ds = TushareDataSource(TOKEN)
    strategy = StockStrategy(ds)
    
    print("测试选股策略...")
    signals = strategy.select_stocks(top_n=5)
    
    print(f"\n选出 {len(signals)} 只标的:")
    for s in signals:
        print(f"  [{s.strategy}] {s.name}({s.ts_code}) 评分:{s.score}")
        print(f"    理由: {'; '.join(s.reason)}")
    
    print("\n测试完成!")
