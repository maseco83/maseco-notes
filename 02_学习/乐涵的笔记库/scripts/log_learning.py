#!/usr/bin/env python3
"""
乐涵数学学习记录脚本
用法：
  python3 log_learning.py "今天学了时分秒" "掌握了"
  python3 log_learning.py "今天学了时分秒" "部分掌握-时间计算还不太熟"
"""

import json
import os
import sys
from datetime import date

VAULT_PATH = os.path.expanduser("~/maseco-notes/maseco-notes/02_学习/乐涵的笔记库/每日学习")
STATS_PATH = os.path.expanduser("~/maseco-notes/maseco-notes/02_学习/乐涵的笔记库/stats.json")

def main():
    if len(sys.argv) < 3:
        print("用法: python3 log_learning.py <内容> <掌握程度> [单元]")
        print("掌握程度: 掌握 / 部分掌握 / 未掌握")
        print("单元: 单元1-8")
        sys.exit(1)
    
    topic = sys.argv[1]
    mastery = sys.argv[2]
    unit = sys.argv[3] if len(sys.argv) > 3 else ""
    
    today = date.today().strftime("%Y-%m-%d")
    filename = f"{today}_{topic.replace('/', '_')[:20]}.md"
    filepath = os.path.join(VAULT_PATH, filename)
    
    content = f"""---
title: {today} {topic}
date: {today}
unit: {unit or "待确认"}
status: completed
score: {mastery}
difficulty: —
---

# 🌟 今日学习

> {topic}

## 今天学了什么
{topic}

## 掌握情况
{mastery}

## AI 观察
待补充...

## 今日金句
（乐涵说的最有价值的一句话）

"""
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✅ 已记录：{filepath}")
    
    # 更新 stats.json
    if os.path.exists(STATS_PATH):
        with open(STATS_PATH, 'r', encoding='utf-8') as f:
            stats = json.load(f)
    else:
        stats = {"daily": [], "units": {}}
    
    stats["daily"].append({
        "date": today,
        "topic": topic,
        "mastery": mastery,
        "unit": unit
    })
    
    with open(STATS_PATH, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    
    print(f"✅ 统计已更新：{STATS_PATH}")

if __name__ == "__main__":
    main()
