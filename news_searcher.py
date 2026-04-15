#!/usr/bin/env python3
"""
新闻搜索模块 - 自动获取财经新闻
使用Kimi Search或备用方案
"""
import sys
import os
import requests
from datetime import datetime

class NewsSearcher:
    """新闻搜索器"""
    
    def __init__(self):
        self.moonshot_key = os.environ.get('MOONSHOT_API_KEY')
        
    def search_news(self, keywords):
        """搜索新闻"""
        if self.moonshot_key:
            return self._search_kimi(keywords)
        else:
            return self._search_backup(keywords)
    
    def _search_kimi(self, keywords):
        """使用Kimi搜索"""
        try:
            from openai import OpenAI
            
            client = OpenAI(
                api_key=self.moonshot_key,
                base_url="https://api.moonshot.cn/v1"
            )
            
            response = client.chat.completions.create(
                model="moonshot-v1-8k",
                messages=[{
                    "role": "user",
                    "content": f"搜索以下关键词的最新新闻：{keywords}"
                }],
                tools=[{
                    "type": "builtin_function",
                    "function": {"name": "$web_search"}
                }]
            )
            
            return response.choices[0].message.content
        except Exception as e:
            print(f"Kimi搜索失败: {e}")
            return None
    
    def _search_backup(self, keywords):
        """备用搜索方案"""
        # 使用新浪财经API获取板块新闻
        try:
            url = f"https://search.api.sina.com.cn/?q={keywords}&c=news&page=1&num=5"
            # 这里简化处理，实际使用时需要解析
            return f"[{datetime.now()}] 新闻搜索: {keywords} (备用模式)"
        except:
            return None
    
    def get_market_news(self):
        """获取市场热点新闻"""
        keywords = [
            "A股 涨停",
            "航运 油价",
            "美伊 停火",
            "航空 燃油"
        ]
        
        results = {}
        for kw in keywords:
            results[kw] = self.search_news(kw)
        
        return results

if __name__ == "__main__":
    searcher = NewsSearcher()
    
    if searcher.moonshot_key:
        print("✅ 使用Kimi搜索")
    else:
        print("⚠️  使用备用搜索（需要配置MOONSHOT_API_KEY）")
    
    # 测试
    news = searcher.get_market_news()
    for kw, content in news.items():
        print(f"\n【{kw}】")
        print(content[:200] if content else "无结果")
