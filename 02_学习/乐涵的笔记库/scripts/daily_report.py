#!/usr/bin/env python3
"""
乐涵数学学习系统 - 每日学习报告生成器

用法:
  python3 daily_report.py "今天学了时分秒" "掌握" "第一单元"
  python3 daily_report.py "今天学了万以内的加法" "部分掌握" "第二单元"
"""

import json
import os
from datetime import date, datetime
from pathlib import Path

VAULT_PATH = Path(os.path.expanduser("~/maseco-notes/maseco-notes/02_学习/乐涵的笔记库"))
STATS_FILE = VAULT_PATH / "stats.json"
REPORT_FILE = VAULT_PATH / "今日学习报告.md"

def chinese_to_int(cn):
    """将中文数字转换为阿拉伯数字"""
    cn_to_num = {
        '一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
        '六': 6, '七': 7, '八': 8, '九': 9, '十': 10
    }
    return cn_to_num.get(cn, None)

def parse_unit_id(unit_id):
    """解析单元ID，支持"第一单元"或"1"格式"""
    if not unit_id:
        return None
    # 尝试直接解析数字
    try:
        return int(unit_id)
    except:
        pass
    # 解析中文数字
    if '单元' in unit_id:
        num_part = unit_id.replace('第', '').replace('单元', '')
        return chinese_to_int(num_part)
    return None

def generate_daily_report(topic, mastery, unit_id):
    today = date.today()
    today_str = today.strftime("%Y-%m-%d")

    # Load current stats
    if STATS_FILE.exists():
        with open(STATS_FILE, 'r', encoding='utf-8') as f:
            stats = json.load(f)
    else:
        stats = {"daily_records": [], "units": []}

    # Add daily record
    record = {
        "date": today_str,
        "topic": topic,
        "mastery": mastery,
        "unit": unit_id
    }
    stats["daily_records"].append(record)

    # Update unit status
    unit_num = parse_unit_id(unit_id)
    if unit_num and 1 <= unit_num <= 8:
        for u in stats["units"]:
            if u["id"] == unit_num:
                if mastery == "掌握":
                    u["status"] = "done"
                    u["mastery"] = 100
                elif mastery == "部分掌握":
                    u["status"] = "in_progress"
                    u["mastery"] = min(u["mastery"] + 30, 99)
                elif mastery == "未掌握":
                    u["status"] = "in_progress"
                    u["mastery"] = max(u["mastery"] - 10, 0)
    
    # Save updated stats
    with open(STATS_FILE, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    
    # Generate report
    completed_units = len([u for u in stats["units"] if u["status"] == "done"])
    total_units = len(stats["units"])
    overall_mastery = sum(u["mastery"] for u in stats["units"]) / total_units if total_units > 0 else 0
    
    report = f"""---
title: {today_str} 学习日报
date: {today_str}
type: daily-report
---

# 📚 乐涵数学学习日报

**日期**: {today_str}  
**学习内容**: {topic}  
**掌握程度**: {mastery}

---

## 今日学习概况

| 项目 | 内容 |
|------|------|
| 📖 单元 | 第{unit_id.replace('第','').replace('单元','')}单元 |
| 📝 主题 | {topic} |
| ✅ 掌握 | {mastery} |

---

## 整体进度

- **已完成单元**: {completed_units}/{total_units}
- **整体掌握度**: {overall_mastery:.1f}%
- **学习天数**: {len(stats['daily_records'])}天

---

## 单元进度

"""
    
    for u in stats["units"]:
        status_icon = {"done": "✅", "in_progress": "🔄", "not_started": "⬜"}.get(u["status"], "⬜")
        report += f"{status_icon} 第{u['id']}单元 {u['name']}: {u['mastery']}%\n"
    
    report += f"""
---

## AI 建议

> 请根据乐涵今天的表现，给出个性化的学习建议和鼓励。

---

*报告生成时间: {datetime.now().strftime("%H:%M")}*
"""
    
    # Save report
    with open(REPORT_FILE, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"✅ 日报已生成: {REPORT_FILE}")
    print(f"\n{report}")
    
    return report

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 4:
        print("用法: python3 daily_report.py <主题> <掌握程度> <单元ID>")
        print("掌握程度: 掌握 / 部分掌握 / 未掌握")
        print("单元ID: 第一单元, 第二单元, ... 第八单元")
        sys.exit(1)
    
    generate_daily_report(sys.argv[1], sys.argv[2], sys.argv[3])
