#!/usr/bin/env python3
"""
妖股监控定时任务入口
由OpenClaw cron定时调用
"""
import sys
import os

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_source import TushareDataSource
from strategy import StockStrategy
from pusher import FeishuPusher
from datetime import datetime

# 配置
TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"
CHAT_ID = "oc_89478fa81425f2e0d0050ca4744ebb5a"

def main():
    """主函数"""
    print(f"[{datetime.now()}] 妖股监控任务启动")
    
    # 初始化
    ds = TushareDataSource(TOKEN)
    strategy = StockStrategy(ds)
    
    # 获取今日日期
    today = ds.get_trade_date(0)
    
    # 选股
    signals = strategy.select_stocks(today, top_n=10)
    
    if not signals:
        print(f"[{datetime.now()}] 今日暂无符合条件的标的")
        # 推送空结果通知
        pusher = FeishuPusher(CHAT_ID)
        pusher.push_message(
            "📊 妖股监控报告",
            f"日期: {today}\n\n今日暂无符合条件的涨停标的。\n\n⏰ {datetime.now().strftime('%H:%M:%S')}"
        )
        return
    
    # 格式化信号
    signal_dicts = [s.to_dict() for s in signals]
    
    # 推送
    pusher = FeishuPusher(CHAT_ID)
    message = pusher.format_stock_message(signal_dicts, today)
    
    print(f"[{datetime.now()}] 发现 {len(signals)} 只标的，准备推送...")
    
    # 输出到stdout，由OpenClaw捕获并推送
    print("\n===FEISHU_PUSH_START===")
    print(message)
    print("===FEISHU_PUSH_END===")
    
    print(f"[{datetime.now()}] 任务完成")

if __name__ == "__main__":
    main()
