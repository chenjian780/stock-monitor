#!/usr/bin/env python3
"""
决策反馈记录 - 用于学习优化
用法: python3 feedback.py <决策编号> <结果:win/loss/skip> [备注]
"""
import sys
import json
from datetime import datetime

LEARNING_FILE = '/Users/chenjian/.openclaw/workspace/stock_monitor_v2/learning_log.json'


def load_learning():
    """加载学习记录"""
    try:
        with open(LEARNING_FILE, 'r') as f:
            return json.load(f)
    except:
        return {"decisions": [], "stats": {"total": 0, "win": 0, "loss": 0, "skip": 0}}


def save_learning(data):
    """保存学习记录"""
    with open(LEARNING_FILE, 'w') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def record_feedback(index, result, note=""):
    """记录反馈"""
    learning = load_learning()
    
    if index < 0 or index >= len(learning["decisions"]):
        print(f"错误: 决策编号 {index} 不存在")
        return False
    
    decision = learning["decisions"][index]
    decision["result"] = result
    decision["feedback"] = note
    decision["feedback_time"] = datetime.now().isoformat()
    
    # 更新统计
    if result == "win":
        learning["stats"]["win"] += 1
    elif result == "loss":
        learning["stats"]["loss"] += 1
    elif result == "skip":
        learning["stats"]["skip"] += 1
    
    save_learning(learning)
    
    print(f"✅ 已记录反馈: 决策{index} → {result}")
    if note:
        print(f"   备注: {note}")
    
    # 显示统计
    stats = learning["stats"]
    total = stats["win"] + stats["loss"] + stats["skip"]
    if total > 0:
        win_rate = stats["win"] / total * 100
        print(f"\n📊 当前胜率: {stats['win']}/{total} = {win_rate:.1f}%")
    
    return True


def list_recent(n=5):
    """列出最近决策"""
    learning = load_learning()
    decisions = learning["decisions"][-n:]
    
    print(f"\n最近 {len(decisions)} 条决策:")
    print("-" * 60)
    
    for i, d in enumerate(decisions):
        idx = len(learning["decisions"]) - len(decisions) + i
        status = d.get("result", "待反馈")
        time = d["time"][:16]  # 截取日期时间
        print(f"[{idx}] {time} {d['type']}: {status}")
        print(f"    {d['msg'][:50]}...")
        if d.get("feedback"):
            print(f"    备注: {d['feedback']}")
        print()


def show_stats():
    """显示统计"""
    learning = load_learning()
    stats = learning["stats"]
    
    print("\n📊 决策统计:")
    print("-" * 40)
    print(f"总决策数: {stats['total']}")
    print(f"盈利: {stats['win']}")
    print(f"亏损: {stats['loss']}")
    print(f"跳过: {stats.get('skip', 0)}")
    
    completed = stats["win"] + stats["loss"]
    if completed > 0:
        win_rate = stats["win"] / completed * 100
        print(f"胜率: {win_rate:.1f}%")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法:")
        print("  python3 feedback.py list              # 列出最近决策")
        print("  python3 feedback.py stats             # 显示统计")
        print("  python3 feedback.py <编号> <结果> [备注]  # 记录反馈")
        print("\n示例:")
        print("  python3 feedback.py 0 win             # 第0条决策盈利")
        print("  python3 feedback.py 1 loss '跌太多了'  # 第1条决策亏损")
        print("  python3 feedback.py 2 skip            # 第2条决策未执行")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "list":
        list_recent()
    elif cmd == "stats":
        show_stats()
    else:
        # 记录反馈
        try:
            index = int(cmd)
            result = sys.argv[2]
            note = sys.argv[3] if len(sys.argv) > 3 else ""
            record_feedback(index, result, note)
        except Exception as e:
            print(f"错误: {e}")
            sys.exit(1)
