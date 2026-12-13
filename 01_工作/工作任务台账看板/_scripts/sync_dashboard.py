#!/usr/bin/env python3
"""
Hermes Task Dashboard Sync Script v2.0
刷新看板统计、同步任务数据、生成日报
核心改进：统一读取 _archive/YYYYMMDD/ 目录，消除双写问题
"""
import os
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

VAULT = Path("/Users/xsx/maseco-notes/maseco-notes")
# 统一数据源：只读取 _archive 目录下的所有卡片
ARCHIVE_DIR = VAULT / "01_工作/工作任务台账看板/_archive"
TASK_CARD_DIR = VAULT / "01_工作/📋_任务卡片"  # 兼容旧目录，不再使用
KANBAN_FILE = VAULT / "01_工作/工作任务台账看板/KANBAN.md"

def parse_frontmatter(filepath):
    """解析 Markdown 文件的 YAML frontmatter"""
    try:
        content = filepath.read_text(encoding="utf-8")
    except Exception as e:
        return None, str(e)
    
    fm = {}
    lines = content.split('\n')
    in_fm = False
    body_start = 0
    
    for i, line in enumerate(lines):
        if line.strip() == '---':
            if not in_fm:
                in_fm = True
                body_start = i + 1
            else:
                # 解析 frontmatter 内容
                for fm_line in lines[1:i]:
                    if ':' in fm_line:
                        key, val = fm_line.split(':', 1)
                        fm[key.strip()] = val.strip()
                in_fm = False
                break
    
    return fm, content[body_start:] if in_fm else ''

def get_all_tasks():
    """获取所有任务卡片 - 统一从 _archive 读取"""
    tasks = []
    
    # 递归读取 _archive 目录下所有 .md 文件
    if ARCHIVE_DIR.exists():
        for md_file in ARCHIVE_DIR.rglob("task-*.md"):
            fm, body = parse_frontmatter(md_file)
            if fm:
                fm['_filename'] = md_file.name
                fm['_filepath'] = str(md_file)
                fm['_archive_date'] = md_file.parent.name  # 提取日期
                tasks.append(fm)
    
    return tasks

def count_by_status(tasks):
    """按状态统计"""
    stats = {
        'total': len(tasks),
        '进行中': 0,
        '待开始': 0,
        '已完成': 0,
        '已归档': 0,
        '逾期': 0,
        '紧急': 0,
    }
    
    today = datetime.now().date()
    for t in tasks:
        status = t.get('status', '未知')
        if status in stats:
            stats[status] += 1
        
        # 检查逾期
        deadline = t.get('deadline', '')
        if deadline and status not in ('已完成', '已归档'):
            try:
                dl_match = re.search(r'(\d{1,2})/(\d{1,2})', deadline)
                if dl_match:
                    month, day = int(dl_match.group(1)), int(dl_match.group(2))
                    dl_date = today.replace(month=month, day=day)
                    if dl_date < today:
                        stats['逾期'] += 1
            except:
                pass
    
    return stats

def update_kanban_stats(stats):
    """更新 KANBAN.md 中的统计数字"""
    if not KANBAN_FILE.exists():
        return
    
    content = KANBAN_FILE.read_text(encoding='utf-8')
    
    # 替换统计数字
    replacements = {
        f'任务卡片总数：{stats["total"]-1}': f'任务卡片总数：{stats["total"]}',
        f'进行中**：待刷新': f'进行中**：{stats["进行中"]}',
        f'已完成**：待刷新': f'已完成**：{stats["已完成"]}',
        f'逾期**：待刷新': f'逾期**：{stats["逾期"]}',
    }
    
    for old, new in replacements.items():
        content = content.replace(old, new)
    
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    content = content.replace('最后更新：2026-07-20', f'最后更新：{now}')
    
    KANBAN_FILE.write_text(content, encoding='utf-8')
    print(f"✅ 看板统计已更新: {json.dumps(stats, ensure_ascii=False)}")

def cleanup_redundant_dir():
    """清理冗余的 📋_任务卡片 目录（如果存在）"""
    if TASK_CARD_DIR.exists():
        import shutil
        shutil.rmtree(TASK_CARD_DIR)
        print(f"🗑️ 已删除冗余目录: {TASK_CARD_DIR}")

if __name__ == '__main__':
    import sys
    
    action = sys.argv[1] if len(sys.argv) > 1 else 'sync'
    
    print(f"🔄 Hermes 任务看板同步脚本 v2.0")
    print(f"📁 数据源: {ARCHIVE_DIR}")
    print()
    
    if action == 'sync':
        stats = count_by_status(get_all_tasks())
        print(f"📊 当前统计: {json.dumps(stats, ensure_ascii=False)}")
        update_kanban_stats(stats)
    
    elif action == 'cleanup':
        cleanup_redundant_dir()
    
    elif action == 'check':
        tasks = get_all_tasks()
        print(f"📋 找到 {len(tasks)} 张卡片:")
        for t in tasks[:5]:
            print(f"   - {t.get('_filename', '')} (status={t.get('status', '')})")
    
    else:
        print(f"用法: python3 sync_dashboard.py [sync|cleanup|check]")
        print(f"  sync   - 刷新看板统计")
        print(f"  cleanup - 删除冗余的 📋_任务卡片 目录")
        print(f"  check  - 检查卡片数量")