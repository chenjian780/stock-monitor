#!/usr/bin/env python3
"""
Tavily 搜索工具 - 用于股票信息搜索
"""
import os
import sys
import json
import requests

TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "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")

def search(query, max_results=5, topic="general"):
    """使用 Tavily 搜索"""
    try:
        response = requests.post(
            "https://api.tavily.com/search",
            headers={"Content-Type": "application/json"},
            json={
                "api_key": TAVILY_API_KEY,
                "query": query,
                "max_results": max_results,
                "topic": topic,
                "search_depth": "basic"
            },
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            return data
        else:
            print(f"搜索失败: {response.status_code}")
            return None
    except Exception as e:
        print(f"搜索错误: {e}")
        return None

def format_results(data):
    """格式化搜索结果"""
    if not data or "results" not in data:
        return "无搜索结果"
    
    lines = [f"🔍 搜索: {data.get('query', '')}\n"]
    
    for i, result in enumerate(data["results"][:5], 1):
        title = result.get("title", "")
        content = result.get("content", "")[:200]
        score = result.get("score", 0)
        lines.append(f"{i}. {title} (相关度: {score:.2f})")
        lines.append(f"   {content}...\n")
    
    return "\n".join(lines)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python3 tavily_search.py '搜索内容' [结果数量]")
        sys.exit(1)
    
    query = sys.argv[1]
    max_results = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    
    data = search(query, max_results)
    if data:
        print(format_results(data))
    else:
        print("搜索失败")
