#!/usr/bin/env python3
"""Task card statistics report."""
import os, re, json, subprocess
from pathlib import Path

# Use ls to list files (avoids unicode path issues)
result = subprocess.run(
    ['ls', '/Users/xsx/maseco-notes/maseco-notes/01_工作/\U0001f4cb_\u4efb\u52a1\u5361\u7247/'],
    capture_output=True, text=True
)
files = [f for f in result.stdout.strip().split('\n') if f.startswith('task-') and f.endswith('.md')]

tasks = []
for fname in sorted(files):
    fpath = '/Users/xsx/maseco-notes/maseco-notes/01_工作/\U0001f4cb_\u4efb\u52a1\u5361\u7247/' + fname
    content = open(fpath, encoding='utf-8').read()
    
    fm = {}
    m = re.search(r'^---\n(.*?)\n---', content, re.DOTALL)
    if m:
        for line in m.group(1).split('\n'):
            if ':' in line:
                k, v = line.split(':', 1)
                fm[k.strip()] = v.strip().strip('"')
    
    title = fm.get('title', fname)
    status_raw = fm.get('status', '?')
    deadline = fm.get('deadline', '')
    progress = fm.get('progress', '')
    updated = fm.get('updated', '')
    
    # Normalize status
    if '\u2705' in status_raw or '已完成' in status_raw:
        actual = '已完成'
    elif '\U0001f7e1' in status_raw or '🟡 进行中' in status_raw or '进行中' == status_raw:
        actual = '进行中'
    elif '\u26aa' in status_raw or '⚪ 待开始' in status_raw or '待开始' == status_raw:
        actual = '待开始'
    else:
        actual = status_raw
    
    tasks.append({
        'file': fname,
        'title': title,
        'status': actual,
        'deadline': deadline[:50] if deadline else '',
        'progress': progress,
        'updated': updated,
    })

# Count by status
counts = {}
for t in tasks:
    s = t['status']
    counts[s] = counts.get(s, 0) + 1

print('=== Task Statistics ===')
print(f'Total: {len(tasks)}')
print(f'Status counts: {json.dumps(counts, ensure_ascii=False)}')

print()
print('=== Overdue / Past Deadline Tasks ===')
for t in tasks:
    dl = t['deadline']
    if dl and t['status'] != '已完成':
        if re.search(r'6/', dl) or re.search(r'6\.\d+', dl) or re.search(r'7\.8', dl) or re.search(r'7\.10', dl) or re.search(r'7\.14', dl) or re.search(r'7\.15', dl) or re.search(r'7\.16', dl) or re.search(r'7\.18', dl) or re.search(r'7\.19', dl):
            print(f'  WARNING: {t["title"]} | deadline: {dl}')

if not any(re.search(r'6/', t['deadline']) or re.search(r'6\.\d+', t['deadline']) or re.search(r'7\.(8|9|10|11|12|13|14|15|16|18|19)', t['deadline'])
           for t in tasks if t['status'] != '已完成' and t['deadline']):
    print('  None identified')

print()
print('=== All Tasks ===')
for status_key in ['进行中', '待开始', '已完成']:
    print(f'\n[{status_key}]')
    for t in tasks:
        if t['status'] == status_key:
            prog = t['progress'] or 'N/A'
            dl = t['deadline'][:40] if t['deadline'] else '--'
            print(f'  - {t["title"]}')
            print(f'    Progress: {prog} | Deadline: {dl}')
