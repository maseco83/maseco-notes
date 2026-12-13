#!/usr/bin/env python3
"""
周/月分析脚本 - 读取变更日志，生成分析报告
存入 Obsidian 的 00_公共配置/🤖_AI自我进化/📅_月度复盘报告/
"""
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import urllib.request

KANBAN_API = "http://localhost:8766/api/tasks"
REPORT_DIR = Path(os.environ.get("REPORT_DIR", "~/maseco-notes/maseco-notes/00_公共配置/🤖_AI自我进化/📅_月度复盘报告")).expanduser()

def get_all_tasks():
    """从看板API获取所有任务"""
    try:
        req = urllib.request.Request(KANBAN_API)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            tasks = data if isinstance(data, list) else data.get("tasks", [])
            return tasks
    except Exception as e:
        print(f"[ERROR] 获取任务失败: {e}")
        return []

def generate_weekly_report():
    """生成周报"""
    today = datetime.now()
    week_start = today - timedelta(days=today.weekday())
    
    tasks = get_all_tasks()
    if not tasks:
        return "没有任务数据"
    
    # 按状态统计
    status_counts = {}
    category_counts = {}
    for t in tasks:
        status = t.get("status", "unknown")
        cat = t.get("category", "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    report = f"## 📊 周报 ({week_start.strftime('%Y-%m-%d')} ~ {today.strftime('%Y-%m-%d')})\n\n"
    report += f"### 任务概览\n"
    report += f"- 总任务数: {len(tasks)}\n"
    report += f"- 待办: {status_counts.get('backlog', 0)}\n"
    report += f"- 进行中: {status_counts.get('progress', 0)}\n"
    report += f"- 已完成: {status_counts.get('done', 0)}\n"
    report += f"- 终止: {status_counts.get('abandoned', 0)}\n\n"
    
    report += f"### 分类统计\n"
    for cat, count in sorted(category_counts.items(), key=lambda x: x[1], reverse=True):
        report += f"- {cat}: {count}\n"
    
    return report

def generate_monthly_report():
    """生成月报"""
    today = datetime.now()
    month_start = today.replace(day=1)
    
    tasks = get_all_tasks()
    if not tasks:
        return "没有任务数据"
    
    # 按状态统计
    status_counts = {}
    category_counts = {}
    for t in tasks:
        status = t.get("status", "unknown")
        cat = t.get("category", "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    report = f"## 📊 月报 ({month_start.strftime('%Y-%m')} ~ {today.strftime('%Y-%m-%d')})\n\n"
    report += f"### 任务概览\n"
    report += f"- 总任务数: {len(tasks)}\n"
    report += f"- 待办: {status_counts.get('backlog', 0)}\n"
    report += f"- 进行中: {status_counts.get('progress', 0)}\n"
    report += f"- 已完成: {status_counts.get('done', 0)}\n"
    report += f"- 终止: {status_counts.get('abandoned', 0)}\n\n"
    
    report += f"### 分类统计\n"
    for cat, count in sorted(category_counts.items(), key=lambda x: x[1], reverse=True):
        report += f"- {cat}: {count}\n"
    
    return report

if __name__ == "__main__":
    mode = os.environ.get("REPORT_MODE", "weekly")  # weekly 或 monthly
    
    if mode == "weekly":
        report = generate_weekly_report()
    elif mode == "monthly":
        report = generate_monthly_report()
    else:
        report = f"未知模式: {mode}"
    
    print(report)
    
    # 保存到 Obsidian
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    today_str = datetime.now().strftime("%Y-%m-%d")
    filename = f"{today_str}_{mode}_report.md"
    filepath = REPORT_DIR / filename
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(report)
    
    print(f"\n报告已保存到: {filepath}")
