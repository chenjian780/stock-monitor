#!/usr/bin/env python3
"""
龙虾量化 - 定时任务统一入口
整合10阶交易系统定时任务
"""
import sys
import os
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime

def run_command(cmd):
    """运行命令"""
    print(f"[{datetime.now()}] 执行: {cmd}")
    os.system(f"cd /Users/chenjian/.openclaw/workspace/stock_monitor_v2 && python3 {cmd}")

def main():
    """主函数 - 由cron调用"""
    import argparse
    
    parser = argparse.ArgumentParser(description='龙虾量化定时任务')
    parser.add_argument('task', choices=[
        'morning',      # 09:00 早盘报告
        'decision',     # 盘中 决策监控
        'close',        # 15:30 收盘报告
        'emotion',      # 盘中 情绪监控
        'timing',       # 盘中 择时信号
        'stoploss',     # 盘中 止损监控
    ], help='任务类型')
    
    args = parser.parse_args()
    
    print(f"\n{'='*60}")
    print(f"🦅 龙虾量化定时任务 - {args.task}")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    if args.task == 'morning':
        # 早盘报告：财经简报 + 择时信号 + 选股
        run_command('falcon.py news')
        run_command('system_10.py timing')
        run_command('system_10.py select')
    
    elif args.task == 'decision':
        # 自动决策：止损/止盈/建仓
        run_command('system_10.py decision')
    
    elif args.task == 'close':
        # 收盘报告：完整复盘
        run_command('falcon.py close')
        run_command('system_10.py full')
    
    elif args.task == 'emotion':
        # 情绪监控
        run_command('system_10.py emotion')
    
    elif args.task == 'timing':
        # 择时信号
        run_command('system_10.py timing')
    
    elif args.task == 'stoploss':
        # 止损监控
        run_command('system_10.py decision')
    
    print(f"\n{'='*60}")
    print(f"✅ 任务完成: {args.task}")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()
