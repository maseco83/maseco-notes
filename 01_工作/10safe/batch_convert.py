#!/usr/bin/env python3
"""Batch document converter for 10safe/文件制度 knowledgebase."""
import os, sys, json, re, hashlib
from pathlib import Path
from datetime import datetime

# Force UTF-8 output
sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None
try:
    sys.stderr.reconfigure(encoding='utf-8')
except Exception:
    pass

import mammoth, pdfplumber, openpyxl

BASE = Path('/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/文件制度')
OUT  = Path('/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/file_docs')

def date_from_path(p):
    src = p.parent.name + '_' + p.name
    m = re.search(r'(\d{4})[^0-9]*(\d{2})[^0-9]*(\d{2})', src)
    if m: return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m2 = re.search(r'(\d{4})(\d{2})(\d{2})', src)
    if m2: return f"{m2.group(1)}-{m2.group(2)}-{m2.group(3)}"
    return ""

def clean(text):
    if not text: return ""
    text = re.sub(r'\n{4,}', '\n\n', text)
    lines = [l.rstrip() for l in text.split('\n') if l.strip()]
    return '\n'.join(lines).strip()

def safe_stem(p):
    s = p.stem
    s = re.sub(r'^~\$|\.(docx?|xlsx?|pdf)$', '', s)
    s = re.sub(r'[\\/:*?"<>|\r\n]', '_', s)
    return (s[:70] + '...') if len(s) > 73 else s

def ext_type(p):
    ext = p.suffix.lower()
    if ext in ('.docx', '.doc'): return 'doc'
    if ext == '.pdf': return 'pdf'
    if ext in ('.xlsx', '.xls'): return 'xlsx'
    if ext == '.zip': return 'zip'
    return 'skip'

def extract_docx(p):
    try:
        with open(str(p), 'rb') as fh:
            result = mammoth.convert_to_html(fh)
            raw = result.value
        raw = re.sub(r'<[^>]+>', '', raw)
        return clean(raw)
    except Exception as e:
        e_str = str(e).replace('\n', '\\n').replace('"', '\\"')[:200]
        return "### ERROR extracting DOCX:\n" + e_str

def extract_pdf(p):
    # Strategy 1: pdfplumber
    try:
        with pdfplumber.open(str(p)) as pdf:
            pages = [clean(pg.extract_text()) for pg in pdf.pages if pg.extract_text() and pg.extract_text().strip()]
        if pages:
            return '\n\n---\n\n'.join(pages)
        print("  info: pdfplumber returned no text (may be scanned)", flush=True)
    except Exception as e:
        pass

    # Strategy 2: pypdf
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(p))
        pages = []
        for pg in reader.pages:
            t = pg.extract_text()
            if t and t.strip():
                pages.append(clean(t))
        if pages:
            return '\n\n---\n\n'.join(pages)
    except Exception as e:
        pass

    try:
        sz = os.path.getsize(str(p))
    except Exception:
        sz = '?'
    return (
        "### **SCANNED / TEXT-UNREADABLE PDF**\n\n"
        "> \u26a0\ufe0f This document is a scanned image or encrypted PDF.\n"
        "> No text layer could be extracted by any engine (pdfplumber + pypdf).\n\n"
        "**File size**: " + str(sz) + "\n"
    )

def extract_xlsx(p):
    try:
        wb = openpyxl.load_workbook(str(p), read_only=True, data_only=True)
        chunks = []
        for sname in wb.sheetnames:
            ws = wb[sname]
            head_written = False
            col_count = 0
            for row in ws.iter_rows():
                vals = [str(c.value) if c.value is not None else '' for c in row]
                if not any(v.strip() for v in vals): continue
                if not head_written:
                    non_empty = sum(1 for v in vals if len(v.strip()) > 0)
                    if non_empty >= 2:
                        chunks.append('| ' + ' | '.join(vals) + ' |')
                        chunks.append('|' + '|---+' * (len(vals) - 1) + '|---|')
                        col_count = len(vals)
                        head_written = True
                else:
                    while len(vals) < col_count: vals.append('')
                    chunks.append('| ' + ' | '.join(vals[:col_count]) + ' |')
        wb.close()
        return '\n'.join(chunks) if head_written else "### Empty XLSX file"
    except Exception as e:
        return "### ERROR extracting XLSX:\n" + str(e)[:500]

def extract_zip(p):
    try:
        import zipfile
        with zipfile.ZipFile(str(p)) as z:
            files_ = z.namelist()
            total_sz = sum(z.getinfo(f).file_size for f in files_)
            lines = ['### ZIP archive contents', '', '| # | Name | Size |\n|--|------|------|']
            for i, f in enumerate(files_[:200], 1):
                sz_kb = z.getinfo(f).file_size / 1024
                fn = f.replace('\\', '/')[-50:] if '/' in f else f
                lines.append('| ' + str(i) + ' | `' + fn[:60] + '` | ' + format(sz_kb, '.1f') + ' KB |')
            if len(files_) > 200:
                lines.append('\n_... and ' + str(len(files_) - 200) + ' more files_')
        return '\n'.join(lines)
    except Exception as e:
        return "### ERROR extracting ZIP:\n" + str(e)[:500]

def extract_doc_code(filename, body_text):
    texts = [filename]
    if body_text and len(body_text) > 20:
        texts.append(body_text[:2000])

    for txt in texts:
        m = re.search(r'([A-Za-z]+[\u5b89\u89c4][（(]\d{4}[)》]\d*\u53f7)', txt)
        if m: return m.group(1)

    # Chinese chars + year bracket in filename
    m2 = re.search(r'([\u4e00-\u9fff]+[（(]\d{4}[)》])', filename)
    if m2:
        candidate = m2.group(1)
        if len(candidate) >= 3: return candidate

    # Number pattern like (2025) in filename
    stem = os.path.splitext(filename)[0]
    cn_chars = [c for c in stem if '\u4e00' <= c <= '\u9fff']
    if len(cn_chars) >= 3:
        return ''.join(cn_chars)

    # Fallback: clean stem
    s = os.path.splitext(filename)[0]
    s = re.sub(r'^~\$|\s+', ' ', s)
    return (s[:60]) if len(s) > 3 else filename[:50]

def extract_keywords(body_text, filename):
    text = (body_text or '') + ' ' + (filename or '')
    kw_pairs = [
        ('安全管理', '安全'), ('风险管控', '风险管控'),
        ('作业现场', '现场作业'), ('安全生产', '安全生产'),
        ('营销', '营销'), ('工作规程', '规程'),
        ('业务指导书', '指南'), ('准则', '准则/规定'),
        ('临时人员', '临时人员'), ('考核', '考核'),
        ('督查', '督查/监管'), ('站班会', '站班会'),
        ('党建领安', '党建'), ('风险评估', '风险评估'),
        ('工器具', '工器具'), ('票证', '票证管理'),
        ('工作计划', '作业计划'), ('人员', '人员管理'),
    ]
    found = []
    for keyword, tag in kw_pairs:
        if keyword.lower() in text.lower():
            if not tag in found: found.append(tag)
    return found[:8] or ['通用文档']

def process_one(filepath, level_dir):
    ftype = ext_type(filepath)
    if ftype == 'skip':
        return {'name': str(filepath), 'status': 'skipped', 'reason': 'unsupported format'}

    body = ""
    if ftype == 'doc': body = extract_docx(filepath)
    elif ftype == 'pdf': body = extract_pdf(filepath)
    elif ftype == 'xlsx': body = extract_xlsx(filepath)
    elif ftype == 'zip': body = extract_zip(filepath)

    date_str = date_from_path(filepath)
    doc_code = extract_doc_code(filepath.name, body[:500])
    keywords = extract_keywords(body, filepath.name)

    safe_name = safe_stem(filepath)
    md_path = OUT / level_dir / (safe_name + '.md')
    if md_path.exists():
        hashid = hashlib.md5(str(filepath).encode()).hexdigest()[:6]
        md_path = md_path.with_name(safe_name + '_' + hashid + '.md')

    ts = datetime.now().strftime('%Y-%m-%d %H:%M')
    try: fsize = os.path.getsize(str(filepath)) / 1024; fsize_str = format(fsize, '.1f')
    except Exception: fsize_str = '?'
    ext_display = filepath.suffix.upper().lstrip('.')

    md_parts = [
        '# ' + (doc_code or filepath.name),
        '',
        '**元数据**',
        '| 项目 | 内容 |',
        '|------|------|',
        '| 层级 | ' + level_dir + ' |',
        '| 发布日期 | ' + (date_str or '未知') + ' |',
        '| 来源目录 | ' + filepath.parent.name + ' |',
        '| 原始文件名 | `' + filepath.name + '` |',
        '| 文件类型 | ' + ext_display + ' |',
        '| 大小 (KB) | ' + fsize_str + ' |',
        '',
        '---',
        '',
    ]

    if 'SCANNED' in body[:30]:
        md_parts.append(body.rstrip())
    else:
        md_parts.extend([body.rstrip(), '', '---', '', '> *Auto-extracted on ' + ts + '*'])

    md_body = '\n'.join(md_parts)

    try:
        with open(str(md_path), 'w', encoding='utf-8') as fh:
            fh.write(md_body)
        write_ok = True
    except Exception as We:
        print("  [WRITE FAIL] " + str(We), flush=True)
        write_ok = False

    return {
        'level': level_dir,
        'md_path': str(md_path),
        'original_file': filepath.name,
        'date_str': date_str,
        'doc_code': doc_code,
        'ext': ext_display,
        'keywords': keywords,
        'written_ok': write_ok,
    }

def build_index(entries):
    by_level = {}
    for e in entries:
        by_level.setdefault(e['level'], []).append(e)

    total = len(entries)
    ok = sum(1 for e in entries if e.get('written_ok', False))
    err = total - ok

    labels_map = {
        '网公司': 'Grid Company (China Southern Grid)',
        '省公司': 'Provincial Company (Guangdong Grid)',
        '地市局': 'Municipal Bureau (Dongguan Power Supply)',
    }
    level_names = ['网公司', '省公司', '地市局']

    def build_rows(lvl):
        ents = sorted(by_level.get(lvl, []), key=lambda e: e.get('date_str', ''))
        lines = []
        for idx, e in enumerate(ents, 1):
            code_s = '`' + e['doc_code'] + '`' if e['doc_code'] else '`N/A`'
            date_d = (e['date_str'] or 'N/A')[:7] if len(e.get('date_str', '')) >= 8 else (e['date_str'] or 'N/A')
            fn_short = e['original_file'].replace('.docx','').replace('.pdf','').replace('.xlsx','')[:40].replace('\\','_') + '.md' if len(e['original_file']) > 45 else e['original_file'].replace('.docx','.md').replace('.pdf','.md').replace('.xlsx','.md')
            link = '[' + fn_short + '](' + e['md_path'] + ')'
            kw_s = ', '.join(e.get('keywords', [])[:3]) or 'N/A'
            lines.append('| ' + str(idx) + ' | ' + code_s + ' | ' + date_d + ' | ' + link + ' | ' + kw_s + ' |')
        return '\n'.join(lines) if lines else '| N/A | N/A | N/A | N/A | N/A |'

    ts = datetime.now().strftime('%Y-%m-%d %H:%M')
    ps = []
    ps.append('# Document Knowledge Base Index\n')
    ps.append('\n**Generated**: ' + ts + '\n')
    ps.append('> All PDF / DOCX / XLSX files from 文件制度/ converted to Markdown.\n\n')

    ps.append('## Summary\n\n')
    ps.append('| Level | Successful | Failed | Total |\n|------|-----------|-------|-------|')
    for lvl in level_names:
        n = len(by_level.get(lvl, []))
        errs = sum(1 for e in by_level.get(lvl, []) if not e.get('written_ok', False))
        ps.append('| ' + labels_map[lvl] + ' | ' + str(n - errs) + ' | ' + str(errs) + ' | ' + str(n) + ' |')
    ps.append('| **Total** | **' + str(ok) + '** | **' + str(err) + '** | **' + str(total) + '** |\n\n')

    ps.append('## Directory Structure\n\n```\nfile_docs/\n+-- index.md            (this file)\n+-- index.json          (metadata)\n')
    for lvl in level_names:
        n = len(by_level.get(lvl, []))
        ps.append('+-- ' + lvl + '/  <-- ' + str(n) + ' documents\n')
    ps.append('```\n')

    for lvl in level_names:
        ents = by_level.get(lvl, [])
        ps.append('\n## ' + labels_map[lvl] + '\n\n**' + str(len(ents)) + ' documents**.\n\n')
        ps.append('| # | Doc Code | Date | File |\n|---|----------|------|------|\n')
        ps.append(build_rows(lvl))

    index_md = '\n'.join(ps)
    with open(str(OUT / 'index.md'), 'w', encoding='utf-8') as fh:
        fh.write(index_md)

    export_data = {
        'metadata': {
            'created_at': ts, 'total_files': total,
            'successful': ok, 'failed': err,
            'levels': level_names,
            'keywords_summary': sorted(set(
                kw for el in by_level.values() for e in el for kw in e.get('keywords', [])
            )),
        },
        'documents': [dict(e) for e in entries],
    }
    with open(str(OUT / 'index.json'), 'w', encoding='utf-8') as fh:
        json.dump(export_data, fh, ensure_ascii=False, indent=2)

    print('\n[Index] index.md -> ' + str(OUT / 'index.md'), flush=True)
    print('[Index] index.json -> ' + str(OUT / 'index.json'), flush=True)

def main():
    print("=" * 60, flush=True)
    print(" Batch document converter started", flush=True)
    print("=" * 60, flush=True)

    OUT.mkdir(parents=True, exist_ok=True)
    for lvl in ['网公司', '省公司', '地市局']:
        (OUT / lvl).mkdir(parents=True, exist_ok=True)

    all_files = []
    for lvl_name in ['网公司', '省公司', '地市局']:
        lvl_path = BASE / lvl_name
        if not lvl_path.exists():
            print("[WARN] Directory missing: " + str(lvl_path), flush=True)
            continue
        for root, dirs, files in os.walk(str(lvl_path)):
            root_p = Path(root)
            for fname in sorted(files):
                fp = root_p / fname
                if fname.startswith('.'): continue
                ext = fp.suffix.lower()
                valid_exts = {'.pdf', '.docx', '.doc', '.xlsx', '.xls', '.zip'}
                if ext in valid_exts:
                    all_files.append((fp, lvl_name))

    # Show file type distribution
    ext_counts = {}
    for fp, _ in all_files:
        ext_counts[fp.suffix.lower()] = ext_counts.get(fp.suffix.lower(), 0) + 1

    ok_fns = ['\u6210\u529f', '\u5931\u8d25', '\u7b49\u5f85']
    print("\nFound " + str(len(all_files)) + " files.\n", flush=True)
    print("File type distribution:", flush=True)
    for ek, ec in sorted(ext_counts.items(), key=lambda x: -x[1]):
        print('   ' + ek + ': ' + str(ec), flush=True)

    total = len(all_files)
    sep_line = '=' * 50
    print('\n' + sep_line + '\nProcess:\n' + sep_line, flush=True)

    entries = []
    for i, (fp, lvl) in enumerate(all_files):
        prefix = '[' + str(i+1) + '/' + str(total) + ']'
        fn_short = fp.name[:60].replace('\\', '/') if len(fp.name) > 65 else fp.name.replace('\\', '/')
        print(prefix + ' ' + fn_short, flush=True)

        try:
            entry = process_one(fp, lvl)
            if entry:
                status = "OK" if entry.get('written_ok', False) else "FAIL"
                kw_str = '[code:' + str(entry['doc_code'])[:15] + '] ' if entry.get('doc_code') else ''
                print('  --> [' + status + '] (' + str(entry.get('ext','?')) + ') ' + kw_str, flush=True)
                entries.append(entry)
            else:
                print("  --> [SKIP]", flush=True)
        except Exception as e_proc:
            err_msg = str(e_proc).replace('\n', ' ')[:60]
            print('  --> [ERR: ' + err_msg + ']', flush=True)

    print('\n\n' + sep_line + '\nBuilding index...', flush=True)
    try: build_index(entries)
    except Exception as e_idx:
        print('[INDEX ERROR] ' + str(e_idx)[:200], flush=True)

    ok_c = sum(1 for e in entries if e.get('written_ok', False)) if entries else 0
    err_c = len(entries) - ok_c if entries else 0

    print('\n' + sep_line + '\n  DONE\n' + sep_line, flush=True)
    print('  Total: ' + str(len(entries)) + ' OK: ' + str(ok_c) + ' Errors: ' + str(err_c), flush=True)

    md_files = [str(p.relative_to(OUT)) for p in OUT.rglob('*.md') if not str(p).endswith('index.md')]
    print("\nGenerated Markdown files:\n", flush=True)
    for lvl in ['网公司', '省公司', '地市局']:
        level_list = sorted([f for f in md_files if '/' + lvl + '/' in f])
        if level_list:
            print('  [' + lvl + ']', flush=True)
            for ff in level_list[:10]:
                print('    ' + ff, flush=True)
            more = len(level_list) - 10
            if more > 0:
                print('    ... +' + str(more) + ' more', flush=True)
    print("\nDone!", flush=True)


if __name__ == '__main__':
    try: main()
    except Exception as global_err:
        print("[FATAL] " + str(global_err)[:300], file=sys.stderr, flush=True)
        sys.exit(1)
