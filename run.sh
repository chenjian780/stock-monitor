#!/bin/bash
# 妖股监控定时任务脚本
# 由OpenClaw cron调用

cd /Users/chenjian/.openclaw/workspace/stock_monitor_v2

# 运行监控并捕获输出
python3 cron_job.py 2>&1
