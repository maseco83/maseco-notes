#!/usr/bin/env python3
"""Task card statistics report."""
import os, re, json
from pathlib import Path

card_dir = Path('/Users/xsx/maseco-notes/maseco-notes/01_工作/任务卡片_backup')
# Use the actual dir name with special chars escaped
card_dir = Path(__file__).parent.parent / '01_工作' / '\U0001f4cb_\U65b9\U4efb\u52a1\u5361\u7247'
if not card_dir.exists():
    # Try raw path
    card_dir = Path('/Users/xsx/maseco-notes/maseco-notes/01_工作/\U0001f4cb_\U4efb\u52a1\u5361\u7247')

tasks = []
for f in sorted(card_dir.glob('task-*.md')):
    content = f.read_text(encoding='utf-8')
    fm = {}
    m = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m:
        for line in m.group(1).split('\n'):
            if ':' in line:
                k, v = line.split(':', 1)
                fm[k.strip()] = v.strip().strip('"')

    title = fm.get('title', f.stem)
    status_raw = fm.get('status', '?')
    deadline = fm.get('deadline', '')
    progress = fm.get('progress', '')

    if '\u2705' in status_raw or '已完成' in status_raw:
        actual = '\u5b8c\u6210\u4e86'
    elif '\U0001f7e1' in status_raw or '\u8fdb\u884c\u4e2d' in status_raw:
        actual = '\u8fdb\u884c\u4e2d'
    elif '\u26aa' in status_raw or '\u5f85\u5f00\u59cb' in status_raw:
        actual = '\u5f85\u5f00\u59cb'
    else:
        actual = status_raw

    tasks.append({
        'file': f.name,
        'title': title,
        'status': actual,
        'deadline': deadline[:50] if deadline else '',
        'progress': progress,
        'updated': fm.get('updated', ''),
    })

counts = {}
for t in tasks:
    s = t['status']
    counts[s] = counts.get(s, 0) + 1

print(f'Total: {len(tasks)}')
print(f'Counts: {json.dumps(counts, ensure_ascii=False)}')

print('\n--- Per-task details ---')
for t in tasks:
    dl = t['deadline']
    overdue = ''
    if dl and t['status'] != '\u5b8c\u6210\u4e86':
        if re.search(r'6/\d+', dl) or re.search(r'6\.\d+', dl) or re.search(r'7\.8', dl) or re.search(r'7\.10', dl) or re.search(r'7\.14', dl) or re.search(r'7\.15', dl) or re.search(r'7\.16', dl) or re.search(r'7\.18', dl) or re.search(r'7\.19', dl):
            overdue = ' [OVERDUE]'
    print(f"  [{t['status']}] {t['title']} | prog={t['progress']} | dl={dl[:40]}{overdue}")
