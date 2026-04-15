#!/usr/bin/env python3
"""
整合推送定时任务
根据时间自动选择推送内容
"""
import sys
import os
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

from datetime import datetime
from pusher import FeishuPusher

CHAT_ID = "oc_89478fa81425f2e0d0050ca4744ebb5a"


def push_morning_report():
    """推送早盘报告（8:30）"""
    try:
        from enhanced_morning_report import enhanced_morning_report
        
        print("[{}] 生成早盘报告...".format(datetime.now()))
        report = enhanced_morning_report()
        
        pusher = FeishuPusher(CHAT_ID)
        success = pusher.push_message("📊 早盘分析报告", report)
        
        if success:
            print("[{}] 早盘报告推送成功".format(datetime.now()))
        else:
            print("[{}] 早盘报告推送失败".format(datetime.now()))
        
        return success
    except Exception as e:
        print(f"[{{}}] 早盘报告生成失败: {e}".format(datetime.now()))
        return False


def push_noon_report():
    """推送午盘简报（12:00）"""
    try:
        from news_crawler import NewsAnalyzer
        
        print("[{}] 生成午盘简报...".format(datetime.now()))
        
        analyzer = NewsAnalyzer()
        news = analyzer.get_morning_brief()
        
        pusher = FeishuPusher(CHAT_ID)
        success = pusher.push_message("📰 午盘财经简报", news)
        
        if success:
            print("[{}] 午盘简报推送成功".format(datetime.now()))
        else:
            print("[{}] 午盘简报推送失败".format(datetime.now()))
        
        return success
    except Exception as e:
        print(f"[{{}}] 午盘简报生成失败: {e}".format(datetime.now()))
        return False


def push_close_report():
    """推送收盘报告（15:30）"""
    try:
        from close_report import generate_close_report
        from top_list_analyzer import TopListAnalyzer
        
        print("[{}] 生成收盘报告...".format(datetime.now()))
        
        # 获取收盘分析
        close_report = generate_close_report()
        
        # 获取龙虎榜分析
        top_analyzer = TopListAnalyzer()
        top_report = top_analyzer.generate_report()
        
        # 合并报告
        combined = close_report + "\n\n" + "="*50 + "\n\n" + top_report
        
        pusher = FeishuPusher(CHAT_ID)
        success = pusher.push_message("📊 收盘复盘 + 龙虎榜", combined)
        
        if success:
            print("[{}] 收盘报告推送成功".format(datetime.now()))
        else:
            print("[{}] 收盘报告推送失败".format(datetime.now()))
        
        return success
    except Exception as e:
        print(f"[{{}}] 收盘报告生成失败: {e}".format(datetime.now()))
        return False


def main():
    """主函数 - 根据当前时间决定推送内容"""
    now = datetime.now()
    hour = now.hour
    minute = now.minute
    
    print("[{}] 整合推送任务启动".format(now))
    
    # 根据时间选择推送类型
    if hour == 8 and 25 <= minute <= 35:
        # 早盘报告 8:30
        push_morning_report()
    elif hour == 12 and 0 <= minute <= 10:
        # 午盘简报 12:00
        push_noon_report()
    elif hour == 15 and 25 <= minute <= 35:
        # 收盘报告 15:30
        push_close_report()
    else:
        print("[{}] 非推送时段，跳过".format(now))
    
    print("[{}] 任务完成".format(datetime.now()))


if __name__ == "__main__":
    main()
