#!/usr/bin/env python3
"""
每日推送脚本 - 早8推送待办 + 晚9推送复盘
读取看板数据，生成中文推送消息
"""
import json
import urllib.request
import os
from datetime import datetime, timedelta
from pathlib import Path

KANBAN_API = "http://localhost:8766/api/tasks"
TASK_DIR = Path(os.environ.get("TASK_DIR", "~/maseco-notes/maseco-notes/01_工作/📋_任务卡片")).expanduser()

def get_today_tasks():
    """从看板API获取今日任务"""
    try:
        req = urllib.request.Request(KANBAN_API)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            tasks = data if isinstance(data, list) else data.get("tasks", [])
            return tasks
    except Exception as e:
        print(f"[ERROR] 获取任务失败: {e}")
        return []

def format_morning_push(tasks):
    """生成早间推送"""
    today = datetime.now().strftime("%Y-%m-%d (%A)")
    
    # 按状态分组
    backlog = [t for t in tasks if t.get("status") == "backlog"]
    progress = [t for t in tasks if t.get("status") == "progress"]
    done = [t for t in tasks if t.get("status") == "done"]
    abandoned = [t for t in tasks if t.get("status") == "abandoned"]
    
    lines = [f"☀️ 早安！{today} 任务概览"]
    lines.append(f"📊 总计: {len(tasks)} 项 | 待办: {len(backlog)} | 进行中: {len(progress)} | 已完成: {len(done)} | 终止: {len(abandoned)}")
    lines.append("")
    
    if progress:
        lines.append("🔵 进行中:")
        for t in progress[:5]:  # 最多显示5个
            title = t.get("title", t.get("name", "?"))[:30]
            cat = t.get("category", "")
            deadline = t.get("deadline", "")
            progress_pct = t.get("progress", 0)
            lines.append(f"  • {title} ({cat}) {progress_pct}% 截止:{deadline}")
    
    if backlog:
        lines.append("⚪ 待办:")
        for t in backlog[:5]:
            title = t.get("title", t.get("name", "?"))[:30]
            cat = t.get("category", "")
            deadline = t.get("deadline", "")
            lines.append(f"  • {title} ({cat}) 截止:{deadline}")
    
    if done:
        lines.append(f"✅ 已完成 ({len(done)}):")
        for t in done[:3]:
            title = t.get("title", t.get("name", "?"))[:30]
            lines.append(f"  • {title}")
    
    return "\n".join(lines)

def format_evening_review(tasks):
    """生成晚间复盘"""
    today = datetime.now().strftime("%Y-%m-%d")
    
    # 按状态分组
    backlog = [t for t in tasks if t.get("status") == "backlog"]
    progress = [t for t in tasks if t.get("status") == "progress"]
    done = [t for t in tasks if t.get("status") == "done"]
    abandoned = [t for t in tasks if t.get("status") == "abandoned"]
    
    lines = [f"🌙 今日复盘 ({today})"]
    lines.append(f"📊 完成: {len(done)} 项 | 推进: {len(progress)} 项 | 新增: {len(backlog)} 项 | 终止: {len(abandoned)} 项")
    lines.append("")
    
    if done:
        lines.append("✅ 今天完成:")
        for t in done:
            title = t.get("title", t.get("name", "?"))[:30]
            lines.append(f"  • {title}")
    
    if progress:
        lines.append("🔵 仍在推进:")
        for t in progress[:5]:
            title = t.get("title", t.get("name", "?"))[:30]
            cat = t.get("category", "")
            progress_pct = t.get("progress", 0)
            lines.append(f"  • {title} ({cat}) {progress_pct}%")
    
    # 明日建议
    urgent = [t for t in backlog if t.get("deadline", "")]
    if urgent:
        lines.append("")
        lines.append("💡 明日建议:")
        for t in urgent[:3]:
            title = t.get("title", t.get("name", "?"))[:30]
            deadline = t.get("deadline", "")
            lines.append(f"  • {title} (截止:{deadline})")
    
    return "\n".join(lines)

if __name__ == "__main__":
    mode = os.environ.get("PUSH_MODE", "morning")  # morning 或 evening
    tasks = get_today_tasks()
    
    if not tasks:
        print("没有任务数据")
        exit(0)
    
    if mode == "morning":
        message = format_morning_push(tasks)
    elif mode == "evening":
        message = format_evening_review(tasks)
    else:
        message = f"未知模式: {mode}"
    
    print(message)
