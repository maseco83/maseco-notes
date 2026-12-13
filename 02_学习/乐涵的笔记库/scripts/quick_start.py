#!/usr/bin/env python3
"""
乐涵数学学习系统 - 快速启动脚本
用法：
  python3 quick_start.py           # 启动看板服务
  python3 quick_start.py record    # 记录学习
  python3 quick_start.py report    # 生成日报
"""

import sys
import json
import os
from pathlib import Path
from datetime import date

VAULT_PATH = Path(os.path.expanduser("~/maseco-notes/maseco-notes/02_学习/乐涵的笔记库"))
STATS_FILE = VAULT_PATH / "stats.json"
REPORT_FILE = VAULT_PATH / "今日学习报告.md"

def start_server():
    """启动HTTP服务"""
    import subprocess
    import threading
    
    server = subprocess.Popen(
        ['python3', '-m', 'http.server', '8767'],
        cwd=str(VAULT_PATH),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )
    
    print(f"✅ 学习看板已启动 (PID: {server.pid})")
    print(f"📊 访问地址: http://localhost:8767/首页.html")
    print(f"📖 按 Ctrl+C 停止服务")
    
    # 保持运行
    try:
        while True:
            import time
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 服务已停止")
        server.terminate()

def record_learning(topic, mastery, unit):
    """记录学习"""
    today = date.today().strftime("%Y-%m-%d")
    
    # 加载数据
    if STATS_FILE.exists():
        with open(STATS_FILE, 'r', encoding='utf-8') as f:
            stats = json.load(f)
    else:
        stats = {"daily_records": [], "units": []}
    
    # 添加记录
    record = {
        "date": today,
        "topic": topic,
        "mastery": mastery,
        "unit": unit
    }
    stats["daily_records"].append(record)
    
    # 更新单元状态
    unit_num = int(unit.replace("第", "").replace("单元", "")) if unit else None
    if unit_num and 1 <= unit_num <= 8:
        for u in stats["units"]:
            if u["id"] == unit_num:
                if mastery == "掌握":
                    u["status"] = "done"
                    u["mastery"] = 100
                elif mastery == "部分掌握":
                    u["status"] = "in_progress"
                    u["mastery"] = min(u.get("mastery", 0) + 30, 99)
                elif mastery == "未掌握":
                    u["status"] = "in_progress"
                    u["mastery"] = max(u.get("mastery", 0) - 10, 0)
    
    # 保存
    with open(STATS_FILE, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 已记录：{today} - {topic} ({mastery})")

def generate_report():
    """生成日报"""
    today = date.today().strftime("%Y-%m-%d")
    
    if not STATS_FILE.exists():
        print("❌ 没有找到统计数据")
        return
    
    with open(STATS_FILE, 'r', encoding='utf-8') as f:
        stats = json.load(f)
    
    completed = len([u for u in stats.get("units", []) if u.get("status") == "done"])
    total = len(stats.get("units", []))
    mastery = sum(u.get("mastery", 0) for u in stats.get("units", [])) // total if total > 0 else 0
    days = len(stats.get("daily_records", []))
    
    report = f"""---
title: {today} 学习日报
date: {today}
type: daily-report
---

# 📚 乐涵数学学习日报

**日期**: {today}  
**学习天数**: {days}天  
**完成单元**: {completed}/{total}  
**整体掌握**: {mastery}%

---

## 今日学习概况

"""
    
    # 最新记录
    recent = stats.get("daily_records", [])[-5:]
    for r in recent:
        report += f"- **{r['date']}**: {r['topic']} ({r['mastery']})\n"
    
    report += """
---

## 单元进度

"""
    
    for u in stats.get("units", []):
        status = "✅" if u["status"] == "done" else "🔄" if u["status"] == "in_progress" else "⬜"
        report += f"{status} 第{u['id']}单元 {u['name']}: {u.get('mastery', 0)}%\n"
    
    report += f"""
---

> 💡 AI建议：请根据乐涵今天的表现，给出个性化的学习建议和鼓励。

---

*报告生成时间: {date.today().strftime("%H:%M")}*
"""
    
    with open(REPORT_FILE, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"✅ 日报已生成: {REPORT_FILE}")
    print(report)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法:")
        print("  python3 quick_start.py           # 启动看板服务")
        print("  python3 quick_start.py record <主题> <掌握程度> <单元>")
        print("  python3 quick_start.py report    # 生成日报")
        print("\n掌握程度: 掌握 / 部分掌握 / 未掌握")
        print("单元格式: 第一单元 / 第二单元 / ... / 第八单元")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "start" or cmd == "serve":
        start_server()
    elif cmd == "record":
        if len(sys.argv) < 5:
            print("❌ 用法: python3 quick_start.py record <主题> <掌握程度> <单元>")
            sys.exit(1)
        record_learning(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == "report":
        generate_report()
    else:
        print(f"❌ 未知命令: {cmd}")
        sys.exit(1)
