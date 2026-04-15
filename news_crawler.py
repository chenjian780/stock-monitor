#!/usr/bin/env python3
"""
实时财经新闻抓取模块
整合多个数据源：新浪财经、东方财富、财联社
"""
import requests
import json
import re
from datetime import datetime
from typing import List, Dict

class NewsCrawler:
    """财经新闻爬虫"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
    
    def get_sina_finance_news(self, limit: int = 10) -> List[Dict]:
        """获取新浪财经要闻"""
        try:
            url = "https://feed.mix.sina.com.cn/api/roll/get?pageid=153&lid=2516&k=&num=20&r=0.5"
            response = self.session.get(url, timeout=10)
            data = response.json()
            
            news_list = []
            if data.get('result') and data['result'].get('data'):
                for item in data['result']['data'][:limit]:
                    news_list.append({
                        'title': item.get('title', ''),
                        'url': item.get('url', ''),
                        'time': item.get('ctime', ''),
                        'source': '新浪财经'
                    })
            return news_list
        except Exception as e:
            print(f"新浪财经获取失败: {e}")
            return []
    
    def get_eastmoney_news(self, limit: int = 10) -> List[Dict]:
        """获取东方财富要闻"""
        try:
            url = "https://www.eastmoney.com/api/news/GetNewsByType?type=1&page=1&limit=20"
            response = self.session.get(url, timeout=10)
            data = response.json()
            
            news_list = []
            if data.get('result') and data['result'].get('data'):
                for item in data['result']['data'][:limit]:
                    news_list.append({
                        'title': item.get('title', ''),
                        'url': item.get('url', ''),
                        'time': item.get('createTime', ''),
                        'source': '东方财富'
                    })
            return news_list
        except Exception as e:
            print(f"东方财富获取失败: {e}")
            return []
    
    def get_24k_hot_news(self, limit: int = 10) -> List[Dict]:
        """获取24K99黄金财经热点"""
        try:
            url = "https://api.fx678.com/v2/news/getNewsList"
            params = {
                'page': 1,
                'pageSize': limit,
                'type': 'hot'
            }
            response = self.session.get(url, params=params, timeout=10)
            data = response.json()
            
            news_list = []
            if data.get('code') == 200 and data.get('data'):
                for item in data['data'][:limit]:
                    news_list.append({
                        'title': item.get('title', ''),
                        'url': item.get('url', ''),
                        'time': item.get('publishTime', ''),
                        'source': '24K财经'
                    })
            return news_list
        except Exception as e:
            print(f"24K财经获取失败: {e}")
            return []
    
    def filter_stock_related(self, news_list: List[Dict], keywords: List[str]) -> List[Dict]:
        """筛选与指定股票相关的新闻"""
        if not keywords:
            return news_list
        
        filtered = []
        for news in news_list:
            title = news.get('title', '')
            for kw in keywords:
                if kw in title:
                    filtered.append(news)
                    break
        return filtered
    
    def get_all_news(self, limit_per_source: int = 10) -> Dict[str, List[Dict]]:
        """获取所有新闻源"""
        return {
            '新浪财经': self.get_sina_finance_news(limit_per_source),
            '东方财富': self.get_eastmoney_news(limit_per_source),
            '24K财经': self.get_24k_hot_news(limit_per_source)
        }


class NewsAnalyzer:
    """新闻分析器"""
    
    def __init__(self):
        self.crawler = NewsCrawler()
    
    def get_morning_brief(self) -> str:
        """获取早盘简报"""
        all_news = self.crawler.get_all_news(limit_per_source=5)
        
        lines = [
            "📰 早盘财经简报",
            f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "="*50,
            ""
        ]
        
        for source, news_list in all_news.items():
            if news_list:
                lines.append(f"\n【{source}】")
                for i, news in enumerate(news_list[:5], 1):
                    lines.append(f"{i}. {news['title']}")
        
        return "\n".join(lines)
    
    def get_stock_news(self, stock_names: List[str], stock_codes: List[str]) -> str:
        """获取指定股票相关新闻"""
        all_news = self.crawler.get_all_news(limit_per_source=10)
        
        # 合并所有新闻
        all_items = []
        for source, news_list in all_news.items():
            all_items.extend(news_list)
        
        # 按时间排序
        all_items.sort(key=lambda x: x.get('time', ''), reverse=True)
        
        # 筛选相关新闻
        keywords = stock_names + stock_codes
        related = self.crawler.filter_stock_related(all_items, keywords)
        
        lines = [
            f"📰 个股新闻监控",
            f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"监控标的: {', '.join(stock_names)}",
            "="*50,
            ""
        ]
        
        if related:
            for i, news in enumerate(related[:10], 1):
                lines.append(f"{i}. [{news['source']}] {news['title']}")
        else:
            lines.append("暂无相关新闻")
        
        return "\n".join(lines)


if __name__ == "__main__":
    analyzer = NewsAnalyzer()
    
    # 测试早盘简报
    print("="*60)
    print("测试早盘简报")
    print("="*60)
    brief = analyzer.get_morning_brief()
    print(brief[:1000])
    print("\n...")
    
    # 测试个股新闻
    print("\n" + "="*60)
    print("测试个股新闻监控")
    print("="*60)
    stock_news = analyzer.get_stock_news(
        stock_names=["平安银行", "中国平安"],
        stock_codes=["000001", "601318"]
    )
    print(stock_news[:1000])
