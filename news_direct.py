#!/usr/bin/env python3
"""
新闻获取 - 直接调用Moonshot API
绕过技能系统，直接用HTTP请求
"""
import requests
import json
from datetime import datetime

MOONSHOT_KEY = "sk-cMubuzyxRK9sHHFYX1OevFhIhz1fVqp63xtMRbnpOnTCiEt9"

def get_news_simple(query):
    """简单直接获取新闻"""
    try:
        response = requests.post(
            "https://api.moonshot.cn/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {MOONSHOT_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "moonshot-v1-8k",
                "messages": [
                    {"role": "system", "content": "你是一个财经助手，请提供最新的股市新闻和分析。"},
                    {"role": "user", "content": query}
                ],
                "temperature": 0.3
            },
            timeout=30
        )
        
        result = response.json()
        return result['choices'][0]['message']['content']
    except Exception as e:
        return f"获取失败: {e}"

def get_daily_news():
    """获取每日财经新闻"""
    queries = [
        "今天A股收盘情况，哪些板块涨得好",
        "今天有哪些股票涨停",
        "航运板块最新消息",
        "航空板块最新消息"
    ]
    
    news = {}
    for q in queries:
        news[q] = get_news_simple(q)
    
    return news

if __name__ == "__main__":
    print(f"📰 财经新闻获取 {datetime.now().strftime('%H:%M')}")
    print("="*60)
    
    # 测试获取一条
    result = get_news_simple("A股今天收盘情况")
    print(result[:500])
