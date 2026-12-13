#!/usr/bin/env python3
"""Debug calendar rendering: simulate JS renderCalendar logic."""
import os, re, json
from datetime import datetime, timedelta

today = datetime(2026, 7, 22)
today_str = "2026-07-22"
start_date = today - timedelta(days=15)  # July 7, 2026

task_dir = '/Users/xsx/maseco-notes/maseco-notes/01_工作/📋_任务卡片'

# Status normalization (mirrors server _normalize_status)
def norm_status(raw):
    raw = str(raw).strip()
    if not raw: return 'backlog'
    for k in ['已完成', '完成']:
        if k in raw: return 'done'
    for k in ['已终止', '终止', '取消']:
        if k in raw: return 'abandoned'
    for k in ['暂缓', '暂停', '挂起']:
        if k in raw: return 'paused'
    for k in ['进行', '🟡']:
        if k in raw: return 'progress'
    if '✅' in raw: return 'done'
    return 'backlog'

# Parse deadline - mirrors browser new Date() behavior
def parse_deadline_simplified(dl):
    """Try to get a date that would cause the task to render."""
    if not dl or dl == '—' or dl == '' or dl is None:
        return 'no_deadline'  # uses today (2026-07-22) as end
    
    # Try ISO-like first
    # Then try patterns like "6/16", "7.8分析报告", etc.
    # In JS: new Date("6/16") → June 16, 2026
    # new Date("7.2形成初稿，待完善（杨完成）") → Invalid Date
    # new Date("早 8 月 / 迟 10 月") → Invalid Date
    
    # Check for slash pattern: M/D or MM/DD
    slash_match = re.match(r'^(\d{1,2})/(\d{1,2})', dl)
    if slash_match:
        m, d = int(slash_match.group(1)), int(slash_match.group(2))
        y = today.year
        if m <= 12 and d <= 31:
            return datetime(y, m, d)
    
    # Check for dot pattern: M.D something  
    dot_match = re.match(r'^(\d{1,2})\.(\d{1,2})(\s|$)', dl)
    if dot_match:
        m, d = int(dot_match.group(1)), int(dot_match.group(2))
        y = today.year
        if m <= 12 and d <= 31:
            return datetime(y, m, d)
    
    # Pattern: M月D日 or M月D
    cn_month = re.search(r'(\d{1,2})月(\d{1,2})', dl)
    if cn_month:
        m, d = int(cn_month.group(1)), int(cn_month.group(2))
        y = today.year
        if m <= 12 and d <= 31:
            return datetime(y, m, d)
    
    # Pattern: DD/MM/YYYY style
    full_slash = re.match(r'^(\d{4})/(\d{1,2})/(\d{1,2})', dl)
    if full_slash:
        y, m, d = int(full_slash.group(1)), int(full_slash.group(2)), int(full_slash.group(3))
        return datetime(y, m, d)
    
    # Everything else is garbage that will produce Invalid Date
    return 'garbage_deadline'

results = []

for fname in sorted(os.listdir(task_dir)):
    if not fname.endswith('.md'):
        continue
    with open(os.path.join(task_dir, fname)) as f:
        content = f.read()
    
    created_m = re.search(r'^created:\s*(.+)', content, re.M)
    deadline_m = re.search(r'^deadline:\s*(.+)', content, re.M)
    status_m = re.search(r'^status:\s*(.+)', content, re.M)
    
    if not created_m:
        continue
        
    fid = fname.split('_')[0]
    status_raw = status_m.group(1).strip() if status_m else '?'
    deadline_raw = deadline_m.group(1).strip() if deadline_m else ''
    created_raw = created_m.group(1).strip()
    
    status_norm = norm_status(status_raw)
    parsed_dl = parse_deadline_simplified(deadline_raw)
    
    try:
        created_dt = datetime.strptime(created_raw, '%Y-%m-%d')
    except:
        created_dt = today
    
    results.append({
        'id': fid,
        'title': fname.replace('.md','').replace(fid+'_', ''),
        'status_raw': status_raw,
        'status_norm': status_norm,
        'created': created_raw,
        'created_dt': created_dt,
        'deadline_raw': deadline_raw,
        'parsed_dl': parsed_dl,
    })

# Filter active (not done, not abandoned)
active = [r for r in results if r['status_norm'] not in ('done', 'abandoned')]
print(f"Total tasks: {len(results)}")
print(f"Active tasks (filtered): {len(active)}")
print()

# Simulate renderCalendar logic
max_date = today  # start with today, then extend by deadlines
for t in active:
    created = t['created_dt']
    if t['parsed_dl'] == 'no_deadline':
        task_end = today
    elif t['parsed_dl'] == 'garbage_deadline':
        # new Date(garbage) → Invalid Date → NaN everywhere
        task_end = None  # Invalid Date
    else:
        task_end = t['parsed_dl']
    
    if task_end and task_end < created:
        task_end = created
    
    task_start = created
    
    # offset calculation
    start_diff = (task_start - start_date).total_seconds()
    start_offset = start_diff / 86400
    
    if task_end:
        end_diff = (task_end - start_date).total_seconds()
        end_offset = end_diff / 86400
    else:
        end_offset = float('nan')
    
    total_days = 60  # approximate
    should_render = not (end_offset < 0) and not (start_offset > total_days)
    
    skip_reason = None
    if not should_render:
        if end_offset < 0:
            skip_reason = f"endOffset={end_offset:.1f} (in past)"
        elif start_offset > total_days:
            skip_reason = f"startOffset={start_offset:.1f} (too far future)"
        elif task_end is None:
            skip_reason = "Invalid Date deadline"
    
    print(f"{t['id']:8s} | status={t['status_raw']:10s} | created={t['created']} | "
          f"dl_raw={t['deadline_raw']!r:35s} | parsed={str(t['parsed_dl']):25s} | "
          f"startOff={start_offset:+.1f} | endOff={end_offset if not task_end else end_offset:+.1f:6s} | "
          f"render={'✓' if should_render else '✗'}" + 
          (f" [{skip_reason}]" if skip_reason else ""))
