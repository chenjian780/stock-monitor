#!/usr/bin/env python3
"""
猎鹰股票交易系统 v3.0 - 统一入口
整合所有能力：监控、分析、决策、学习
"""
import sys
import os
sys.path.insert(0, '/Users/chenjian/.openclaw/workspace/stock_monitor_v2')

import json
import subprocess
from datetime import datetime

# 统一配置
CONFIG = {
    "version": "3.0",
    "name": "猎鹰股票交易系统",
    "chat_id": "oc_89478fa81425f2e0d0050ca4744ebb5a",
    
    # 持仓配置
    "holdings": {
        "000001.SZ": {"name": "平安银行", "cost": 11.05, "stop_loss": 0.15, "target": 0.10, "type": "长线"},
        "601318.SH": {"name": "中国平安", "cost": 57.53, "stop_loss": 0.15, "target": 0.15, "type": "长线"},
        "000420.SZ": {"name": "吉林化纤", "cost": 4.97, "stop_loss": 0.07, "target": 0.10, "type": "短线"},
        "002408.SZ": {"name": "齐翔腾达", "cost": 6.90, "stop_loss": 0.07, "target": 0.10, "type": "短线"},
        "600744.SH": {"name": "华银电力", "cost": 7.25, "stop_loss": 0.07, "target": 0.10, "type": "短线"},
    },
    
    # 建仓目标
    "targets": {
        "601138.SH": {"name": "工业富联", "target": 49.0},
        "000333.SZ": {"name": "美的集团", "target": 75.0},
        "600519.SH": {"name": "贵州茅台", "target": 1500.0},
        "688981.SH": {"name": "中芯国际", "target": 80.0},
    },
    
    # 关注板块（用于财经新闻）
    "sectors": ["银行", "新能源", "电力", "化工"],
}


class FalconTradingSystem:
    """猎鹰交易系统 - 统一入口"""
    
    def __init__(self):
        self.config = CONFIG
        print(f"🦅 {self.config['name']} v{self.config['version']}")
        print("="*50)
    
    def run_morning_report(self):
        """运行早盘报告"""
        print("\n📊 生成早盘报告...")
        try:
            from skill_enhanced_morning import skill_enhanced_morning_report
            from pusher import FeishuPusher
            
            report = skill_enhanced_morning_report()
            pusher = FeishuPusher(self.config['chat_id'])
            pusher.push_message("📊 早盘分析报告", report)
            print("✅ 早盘报告已推送")
            return True
        except Exception as e:
            print(f"❌ 早盘报告失败: {e}")
            return False
    
    def run_system_10(self, command='full'):
        """运行10阶交易系统"""
        print(f"\n🦅 运行10阶交易系统 [{command}]...")
        try:
            import subprocess
            result = subprocess.run(
                ['python3', 'system_10.py', command],
                capture_output=True,
                text=True,
                timeout=60,
                cwd='/Users/chenjian/.openclaw/workspace/stock_monitor_v2'
            )
            print(result.stdout)
            if result.stderr:
                print(f"⚠️ 警告: {result.stderr[:200]}")
            return True
        except Exception as e:
            print(f"❌ 10阶系统失败: {e}")
            return False
    
    def run_auto_decision(self):
        """运行自主决策监控"""
        print("\n🎯 运行自主决策监控...")
        return self.run_system_10('decision')
    
    def run_close_report(self):
        """运行收盘报告"""
        print("\n📈 生成收盘报告...")
        try:
            from close_report import generate_close_report
            from top_list_analyzer import TopListAnalyzer
            from pusher import FeishuPusher
            
            close_report = generate_close_report()
            top_analyzer = TopListAnalyzer()
            top_report = top_analyzer.generate_report()
            
            combined = close_report + "\n\n" + "="*50 + "\n\n" + top_report
            
            pusher = FeishuPusher(self.config['chat_id'])
            pusher.push_message("📊 收盘复盘 + 龙虎榜", combined)
            print("✅ 收盘报告已推送")
            return True
        except Exception as e:
            print(f"❌ 收盘报告失败: {e}")
            return False
    
    def run_news_briefing(self):
        """运行财经简报"""
        print("\n📰 生成财经简报...")
        try:
            script_path = '/Users/chenjian/.openclaw/workspace/skills/finance-news-briefing/scripts/pipeline_cli.py'
            result = subprocess.run(
                ['python3', script_path, 'pipeline', '--output', 'json'],
                capture_output=True,
                text=True,
                timeout=120
            )
            
            # 解析简报
            briefing = None
            for line in result.stdout.split('\n'):
                if line.strip().startswith('{'):
                    try:
                        data = json.loads(line)
                        if data.get('success') and data.get('briefing'):
                            briefing = data['briefing']
                            break
                    except:
                        continue
            
            if briefing:
                from pusher import FeishuPusher
                pusher = FeishuPusher(self.config['chat_id'])
                pusher.push_message("📰 财经简报", briefing)
                print("✅ 财经简报已推送")
            else:
                print("⚠️ 暂无重要财经新闻")
            
            return True
        except Exception as e:
            print(f"❌ 财经简报失败: {e}")
            return False
    
    def show_status(self):
        """显示系统状态"""
        print("\n📋 系统状态")
        print("-"*50)
        print(f"持仓股票: {len(self.config['holdings'])} 只")
        for code, info in self.config['holdings'].items():
            print(f"  • {info['name']} ({code}) - {info['type']}")
        
        print(f"\n建仓目标: {len(self.config['targets'])} 只")
        for code, info in self.config['targets'].items():
            print(f"  • {info['name']} ({code}) ≤ {info['target']}元")
        
        print(f"\n关注板块: {', '.join(self.config['sectors'])}")
        print("-"*50)
    
    def run_risk_report(self):
        """运行风险量化报告"""
        print("\n📊 生成风险量化报告...")
        try:
            from risk_time_module import get_comprehensive_risk_report
            from pusher import FeishuPusher
            
            report = get_comprehensive_risk_report()
            pusher = FeishuPusher(self.config['chat_id'])
            pusher.push_message("📊 风险量化与时序规划", report)
            print("✅ 风险报告已推送")
            return True
        except Exception as e:
            print(f"❌ 风险报告失败: {e}")
            return False
    
    def run_macro(self):
        """运行宏观监控"""
        print("\n🌍 运行宏观监控...")
        try:
            from macro_monitor import MacroMonitor
            monitor = MacroMonitor()
            monitor.run()
            return True
        except Exception as e:
            print(f"❌ 宏观监控失败: {e}")
            return False
    
    def run_announcement(self):
        """运行公告监控"""
        print("\n📢 运行公告监控...")
        try:
            from announcement_monitor import AnnouncementMonitor
            monitor = AnnouncementMonitor()
            monitor.run()
            return True
        except Exception as e:
            print(f"❌ 公告监控失败: {e}")
            return False
    
    def run_all(self):
        """运行所有模块"""
        self.show_status()
        self.run_morning_report()
        self.run_auto_decision()
        self.run_macro()
        self.run_announcement()
        self.run_news_briefing()
        print("\n✅ 所有模块运行完成")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='猎鹰股票交易系统 v3.0 + 10阶量化')
    parser.add_argument('command', choices=[
        'morning',      # 早盘报告
        'decision',     # 自主决策
        'close',        # 收盘报告
        'news',         # 财经简报
        'macro',        # 宏观监控
        'announcement', # 公告监控
        'all',          # 全部运行
        'status',       # 系统状态
        'monitor',      # 10阶-实时监控
        'select',       # 10阶-选股信号
        'timing',       # 10阶-择时信号
        'emotion',      # 10阶-情绪周期
        'position',     # 10阶-仓位管理
        'full',         # 10阶-完整报告
    ], help='运行命令')
    
    args = parser.parse_args()
    
    system = FalconTradingSystem()
    
    if args.command == 'morning':
        system.run_morning_report()
    elif args.command == 'decision':
        system.run_auto_decision()
    elif args.command == 'close':
        system.run_close_report()
    elif args.command == 'news':
        system.run_news_briefing()
    elif args.command == 'macro':
        system.run_macro()
    elif args.command == 'announcement':
        system.run_announcement()
    elif args.command == 'all':
        system.run_all()
    elif args.command == 'status':
        system.show_status()
    elif args.command in ['monitor', 'select', 'timing', 'emotion', 'position', 'full']:
        system.run_system_10(args.command)


if __name__ == "__main__":
    main()
