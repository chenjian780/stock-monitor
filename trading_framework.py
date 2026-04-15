#!/usr/bin/env python3
"""
股票交易系统框架 - 固定执行流程
每天自动运行，只更新持仓数据
"""
import sys
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from data_source import TushareDataSource
from datetime import datetime, timedelta
import json
import os

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"
CONFIG_FILE = "/Users/chenjian/.openclaw/workspace/stock_monitor_v2/trading_config.json"

# 固定评分标准
SCORE_RULES = {
    "trend": {"weight": 25, "limit_up": 25, "strong": 20, "good": 15},
    "volume": {"weight": 20, "high": 20, "medium": 15, "low": 10},
    "price": {"weight": 20, "low": 20, "medium": 15, "high": 10},
    "activity": {"weight": 20, "continuous": 20, "first": 10},
    "market": {"weight": 15, "strong": 15, "normal": 10}
}

# 风控纪律
RISK_RULES = {
    "stop_loss": -5,
    "target": 10,
    "max_daily_loss": -3,
    "max_position_per_stock": 2000
}

class TradingFramework:
    """交易系统框架"""
    
    def __init__(self):
        self.ds = TushareDataSource(TOKEN)
        self.config = self.load_config()
    
    def load_config(self):
        """加载配置"""
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        return {
            "holdings": [],
            "cash": 3954,
            "daily_plan": {},
            "date": datetime.now().strftime('%Y%m%d')
        }
    
    def save_config(self):
        """保存配置"""
        with open(CONFIG_FILE, 'w') as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)
    
    def calculate_score(self, stock, yesterday_data=None):
        """计算评分 - 固定标准"""
        score = 0
        details = []
        
        pct_chg = stock.get('pct_chg', 0)
        price = stock.get('close', 0)
        amount = stock.get('amount', 0)
        ts_code = stock.get('ts_code', '')
        
        # 1. 趋势强度 (25分)
        if pct_chg >= 9.5:
            score += 25
            details.append("涨停(+25)")
        elif pct_chg >= 5:
            score += 20
            details.append("强势(+20)")
        elif pct_chg >= 3:
            score += 15
            details.append("良好(+15)")
        
        # 2. 量价关系 (20分)
        if amount > 100000:  # 1亿
            score += 20
            details.append("放量(+20)")
        elif amount > 50000:
            score += 15
            details.append("活跃(+15)")
        else:
            score += 10
            details.append("一般(+10)")
        
        # 3. 位置估值 (20分)
        if price < 20:
            score += 20
            details.append("低价(+20)")
        elif price < 50:
            score += 15
            details.append("适中(+15)")
        else:
            score += 10
            details.append("高价(+10)")
        
        # 4. 股性活跃 (20分)
        if yesterday_data:
            y_stock = next((s for s in yesterday_data if s['ts_code'] == ts_code), None)
            if y_stock and y_stock.get('pct_chg', 0) >= 9.5:
                score += 20
                details.append("连板(+20)")
            else:
                score += 10
                details.append("首板(+10)")
        else:
            score += 10
            details.append("首板(+10)")
        
        # 5. 市场环境 (15分)
        if pct_chg >= 9.5 and amount > 50000:
            score += 15
            details.append("强势(+15)")
        else:
            score += 10
            details.append("正常(+10)")
        
        # 风控扣分
        if price > 100:
            score -= 10
            details.append("高价股(-10)")
        if amount < 10000:
            score -= 10
            details.append("不活跃(-10)")
        
        return score, details
    
    def scan_market(self, trade_date=None):
        """全市场扫描"""
        if not trade_date:
            trade_date = datetime.now().strftime('%Y%m%d')
        
        print(f"🔥 全市场扫描 - {trade_date}")
        print("="*70)
        
        # 获取数据
        daily_data = self.ds.get_daily(trade_date)
        if not daily_data:
            print("今日数据未更新，使用昨日数据")
            daily_data = self.ds.get_daily(
                (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
            )
        
        yesterday_data = self.ds.get_daily(
            (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        )
        
        print(f"获取到 {len(daily_data)} 只股票")
        
        # 评分筛选
        scored_stocks = []
        for stock in daily_data:
            pct_chg = stock.get('pct_chg', 0)
            if pct_chg >= 3:  # 只计算涨幅>3%的
                score, details = self.calculate_score(stock, yesterday_data)
                if score >= 60:
                    scored_stocks.append({
                        "stock": stock,
                        "score": score,
                        "details": details
                    })
        
        # 排序
        scored_stocks.sort(key=lambda x: x["score"], reverse=True)
        
        print(f"筛选出 {len(scored_stocks)} 只达标(评分≥60)")
        
        return scored_stocks[:20]  # 返回TOP20
    
    def check_holdings(self):
        """检查持仓"""
        print("\n💼 持仓检查")
        print("="*70)
        
        for holding in self.config.get("holdings", []):
            code = holding["code"]
            cost = holding["cost"]
            shares = holding["shares"]
            
            # 获取实时价格
            from sina_datasource import SinaRealTimeDataSource
            sina = SinaRealTimeDataSource()
            realtime = sina.get_realtime_price(code)
            
            if realtime:
                price = realtime["price"]
                profit_pct = (price - cost) / cost * 100
                
                print(f"\n{holding['name']} ({code})")
                print(f"  成本: {cost:.2f}元 | 现价: {price:.2f}元")
                print(f"  盈亏: {profit_pct:+.2f}%")
                
                # 止损提醒
                if profit_pct < -7:
                    print(f"  ⛔ 紧急！已超止损线，立即卖出！")
                elif profit_pct < -5:
                    print(f"  ⚠️ 警告！接近止损线，准备卖出！")
                elif profit_pct > 3:
                    print(f"  💡 可做T高抛")
    
    def generate_plan(self, top_stocks):
        """生成交易计划"""
        print("\n🎯 明日交易计划")
        print("="*70)
        
        candidates = []
        for item in top_stocks[:5]:  # 取TOP5
            s = item["stock"]
            if item["score"] >= 90:  # 只推荐90分以上
                candidates.append({
                    "code": s["ts_code"],
                    "price": s["close"],
                    "score": item["score"]
                })
        
        # 保存到配置
        self.config["daily_plan"] = {
            "date": datetime.now().strftime('%Y%m%d'),
            "candidates": candidates,
            "buy_time": "09:30",
            "conditions": "高开<3%"
        }
        self.save_config()
        
        print(f"已选定 {len(candidates)} 只候选股")
        for c in candidates:
            print(f"  • {c['code']}: {c['price']:.2f}元 (评分:{c['score']})")
    
    def run_daily(self):
        """每日执行"""
        print("\n" + "="*70)
        print(f"🦅 交易系统框架 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)
        
        # 1. 检查持仓
        self.check_holdings()
        
        # 2. 扫描市场
        top_stocks = self.scan_market()
        
        # 3. 生成计划
        self.generate_plan(top_stocks)
        
        print("\n" + "="*70)
        print("✅ 每日任务完成！")
        print("="*70)

if __name__ == "__main__":
    framework = TradingFramework()
    framework.run_daily()
