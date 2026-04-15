#!/usr/bin/env python3
"""
检查Tushare可用接口和积分
"""
import requests

TOKEN = "2b198c066f602fba93060a73c0aa2da79b6eb32715ebf895ecf685da"

def check_user_info():
    """检查用户信息"""
    url = "http://api.tushare.pro"
    data = {
        "api_name": "user_info",
        "token": TOKEN,
        "params": {},
        "fields": ""
    }
    
    try:
        response = requests.post(url, json=data, timeout=30)
        result = response.json()
        
        if result.get("code") == 0:
            items = result.get("data", {}).get("items", [])
            if items:
                fields = result.get("data", {}).get("fields", [])
                info = dict(zip(fields, items[0]))
                print("用户信息:")
                for k, v in info.items():
                    print(f"  {k}: {v}")
        else:
            print(f"错误: {result.get('msg')}")
    except Exception as e:
        print(f"请求失败: {e}")

def test_daily():
    """测试日线数据接口"""
    url = "http://api.tushare.pro"
    data = {
        "api_name": "daily",
        "token": TOKEN,
        "params": {"ts_code": "000001.SZ", "trade_date": "20260407"},
        "fields": ""
    }
    
    try:
        response = requests.post(url, json=data, timeout=30)
        result = response.json()
        
        print(f"\ndaily接口:")
        print(f"  code: {result.get('code')}")
        print(f"  msg: {result.get('msg')}")
        
        if result.get("code") == 0:
            items = result.get("data", {}).get("items", [])
            print(f"  数据条数: {len(items)}")
            if items:
                print(f"  示例数据: {items[0]}")
    except Exception as e:
        print(f"请求失败: {e}")

def test_stock_basic():
    """测试股票基础信息接口"""
    url = "http://api.tushare.pro"
    data = {
        "api_name": "stock_basic",
        "token": TOKEN,
        "params": {},
        "fields": ""
    }
    
    try:
        response = requests.post(url, json=data, timeout=30)
        result = response.json()
        
        print(f"\nstock_basic接口:")
        print(f"  code: {result.get('code')}")
        print(f"  msg: {result.get('msg')}")
        
        if result.get("code") == 0:
            items = result.get("data", {}).get("items", [])
            print(f"  数据条数: {len(items)}")
    except Exception as e:
        print(f"请求失败: {e}")

if __name__ == "__main__":
    check_user_info()
    test_daily()
    test_stock_basic()
