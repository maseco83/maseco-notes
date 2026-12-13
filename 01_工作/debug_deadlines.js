#!/usr/bin/env python3
"""Check what JS new Date() would do for each deadline."""
import os, re, json, subprocess

task_dir = '/Users/xsx/maseco-notes/maseco-notes/01_工作/📋_任务卡片'
# Use node.js to check exact JS new Date() behavior
results = []

for fname in sorted(os.listdir(task_dir)):
    if not fname.endswith('.md'):
        continue
    with open(os.path.join(task_dir, fname)) as f:
        content = f.read()
    
    dm = re.search(r'^deadline:\s*(.+)', content, re.M)
    cm = re.search(r'^created:\s*(.+)', content, re.M)
    sm = re.search(r'^status:\s*(.+)', content, re.M)
    
    if not cm:
        continue
    
    dl_raw = dm.group(1).strip() if dm else ''
    cr_raw = cm.group(1).strip()
    st_raw = sm.group(1).strip() if sm else ''
    
    fid = fname.split('_')[0]
    results.append((fid, cr_raw, dl_raw, st_raw))

# Ask node to parse each one
js_deadlines = set()
for _, _, dl, _ in results:
    js_deadlines.add(dl)

# Build a JS script that tests all unique deadline strings
js_lines = ['']
for dl in sorted(js_deadlines):
    dl_esc = dl.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n')
    js_lines.append(f'let d = new Date("{dl_esc}"); console.log(JSON.stringify("{dl_esc}") + " => " + d.toISOString() + " valid=" + (!isNaN(d)));')

script = '\n'.join(js_lines)
r = subprocess.run(['node', '-e', script], capture_output=True, text=True)
print(r.stdout)
if r.stderr:
    print("STDERR:", r.stderr[:500])
