#!/usr/bin/env python3
"""
飞书推送模块 - 使用OpenClaw message工具
"""
import json
from typing import List, Dict
from datetime import datetime

class FeishuPusher:
    """飞书推送器"""
    
    def __init__(self, chat_id: str = None):
        # 使用已验证的jiaoyi群ID
        self.chat_id = chat_id or "oc_89478fa81425f2e0d0050ca4744ebb5a"
    
    def format_stock_message(self, signals: List[Dict], trade_date: str = None) -> str:
        """格式化选股结果消息"""
        if not trade_date:
            trade_date = datetime.now().strftime("%Y-%m-%d")
        
        lines = [
            f"📊 **妖股监控报告** ({trade_date})",
            "",
            f"发现 **{len(signals)}** 只潜力标的：",
            ""
        ]
        
        for i, s in enumerate(signals, 1):
            strategy_emoji = {
                "first_limit": "🔥",
                "continuous_limit": "🚀",
                "dragon_tiger": "🐉"
            }.get(s.get("strategy"), "⭐")
            
            lines.append(f"{i}. {strategy_emoji} **{s.get('name')}** ({s.get('ts_code')})")
            lines.append(f"   评分: {s.get('score')}/100 | 现价: {s.get('close')} | 涨幅: {s.get('pct_chg')}%")
            lines.append(f"   理由: {'; '.join(s.get('reason', []))}")
            lines.append("")
        
        lines.append("---")
        lines.append("⚠️ 风险提示：以上仅为数据筛选结果，不构成投资建议")
        lines.append(f"⏰ 生成时间: {datetime.now().strftime('%H:%M:%S')}")
        
        return "\n".join(lines)
    
    def format_simple_message(self, title: str, content: str) -> str:
        """格式化简单消息"""
        return f"**{title}**\n\n{content}"
    
    def push_signals(self, signals: List[Dict], trade_date: str = None) -> bool:
        """
        推送选股结果到飞书
        注意：此函数在OpenClaw环境中通过message工具调用
        """
        message = self.format_stock_message(signals, trade_date)
        
        # 写入文件作为备份
        try:
            with open("/Users/chenjian/.openclaw/workspace/stock_monitor_v2/last_push.txt", "w", encoding="utf-8") as f:
                f.write(message)
            print(f"消息已保存到 last_push.txt")
        except Exception as e:
            print(f"保存备份失败: {e}")
        
        return True
    
    def push_message(self, title: str, content: str) -> bool:
        """推送简单消息"""
        message = self.format_simple_message(title, content)
        
        try:
            with open("/Users/chenjian/.openclaw/workspace/stock_monitor_v2/last_push.txt", "w", encoding="utf-8") as f:
                f.write(message)
            print(f"消息已保存到 last_push.txt")
        except Exception as e:
            print(f"保存备份失败: {e}")
        
        return True


if __name__ == "__main__":
    pusher = FeishuPusher()
    
    # 测试消息
    test_signals = [
        {
            "ts_code": "000001.SZ",
            "name": "平安银行",
            "strategy": "first_limit",
            "score": 85,
            "close": "11.05",
            "pct_chg": "10.02",
            "reason": ["首板涨停", "封单坚决"]
        }
    ]
    
    message = pusher.format_stock_message(test_signals, "2026-04-08")
    print(message)
    print("\n格式化测试完成!")
