#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File system knowledgebase converter
Traverses PDF/DOCX/XLSX files organized by level (网公司, 省公司, 地市局)
Extracts text and converts to markdown, generates unified index.
"""

import os
import sys
import json
import re
from pathlib import Path
from datetime import datetime
import subprocess

subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'mammoth', 'pdfplumber', 'openpyxl'])

import mammoth
import pdfplumber
import openpyxl

BASE_DIR = Path(__file__).parent / '\u6587\u4ef6\u5236\u5ea6'
OUTPUT_DIR = Path(__file__).parent / 'file_docs'


def extract_date_from_path(file_path):
    text = file_path.name
    dates = re.findall(r'(\d{8})', text)
    if dates:
        d = dates[0]
        try:
            return f"{d[0:4]}-{d[4:6]}-{d[6:8]}"
        except Exception:
            pass
    return ""


def clean_text(text):
    if not text:
        return ""
    text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
    lines = [line.rstrip() for line in text.split('\n')]
    text = '\n'.join(line for line in lines if line.strip())
    return text.strip()


def extract_filename_clean(file_path):
    stem = file_path.stem
    stem = re.sub(r'^~\$', '', stem)
    stem = stem.replace('.docx', '').replace('.doc', '')
    stem = stem.replace('.xlsx', '').replace('.xls', '')
    stem = stem.replace('.pdf', '')
    stem = re.sub(r'\s+', ' ', stem)
    if len(stem) > 80:
        stem = stem[:77] + '...'
    return stem


def extract_docx_content(file_path):
    try:
        with open(file_path, 'rb') as f:
            result = mammoth.convert_to_html(f)
            html = result.value
            text = clean_text(html)
            text = re.sub(r'<[^>]+>', '', text)
            text = clean_text(text)
            return text
    except Exception as e:
        return "### DOCX read failed:\n\nError: " + str(e)


def extract_pdf_content(file_path):
    pages = []

    try:
        with pdfplumber.open(file_path) as pdf:
            print(f"  [INFO] Trying pdfplumber for {file_path.name}...", flush=True)
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages.append(text)

        if pages and any(p.strip() for p in pages):
            return '\n\n---\n\n'.join(clean_text(page) for page in pages if page.strip())
    except Exception as e1:
        print(f"  [WARN] pdfplumber failed: {str(e1)[:80]}, trying fallback...", flush=True)

    try:
        result = subprocess.run(['pdftotext', '-layout', str(file_path), '-'],
                              capture_output=True, text=True, timeout=30)
        if result.returncode == 0 and result.stdout.strip():
            print(f"  [OK] pdftotext extracted content", flush=True)
            return clean_text(result.stdout)
    except Exception:
        pass

    try:
        from pypdf import PdfReader
        reader = PdfReader(str(file_path))
        text_pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and text.strip():
                text_pages.append(text)
        if text_pages:
            print(f"  [OK] pypdf extracted content ({len(text_pages)} pages)", flush=True)
            return '\n\n---\n\n'.join(clean_text(t) for t in text_pages if t.strip())
    except Exception as e2:
        pass

    return "### PDF text extraction failed:\n\nThis PDF may be:\n- **Scanned image PDF**: content stored as images without text layer.\n- **Encrypted PDF**: password protected.\n- **Corrupted file**: cannot parse normally.\n\nRecommend using OCR tools (e.g. Adobe Acrobat, ABBYY FineReader) to extract text."


def extract_xlsx_content(file_path):
    try:
        wb = openpyxl.load_workbook(str(file_path), read_only=True, data_only=True)
        sections = []

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            heading_row = None
            for row in ws.iter_rows():
                values = [str(cell.value) if cell.value is not None else '' for cell in row]
                if not any(v.strip() for v in values):
                    continue
                if heading_row is None:
                    non_empty = sum(1 for v in values if len(v.strip()) > 0)
                    if non_empty >= 2:
                        sections.append(f"\n#### {sheet_name}\n\n| {' | '.join(v.strip() for v in values if v.strip())} |")
                        heading_row = True
                else:
                    row_text = '| ' + ' | '.join(values) + ' |'
                    sections.append(row_text)

        wb.close()
        result = '\n'.join(sections)
        return f"## Sheet list\n\nTotal sheets: {len(wb.sheetnames)}\n\n{result}" if sections else "### XLSX read failed: file is empty"
    except Exception as e:
        return "### XLSX read failed:\n\nError: " + str(e)


def extract_zip_content(file_path):
    try:
        import zipfile
        with zipfile.ZipFile(str(file_path), 'r') as z:
            files = z.namelist()
            total_size = sum(z.getinfo(f).file_size for f in files)
            lines = []
            lines.append(f"## ZIP file\n\nTotal files: {len(files)}\nSize: {total_size / 1024:.2f} KB\n")
            lines.append("### File list:\n\n| # | Name | Size |\n|--|------|------|")
            for i, f in enumerate(files[:50], 1):
                size_kb = z.getinfo(f).file_size / 1024
                lines.append(f"| {i} | `{f[:60]}` | {size_kb:.1f} KB |")
            if len(files) > 50:
                lines.append(f"\n... and {len(files)-50} more files")
            return '\n'.join(lines)
    except Exception as e:
        return "### ZIP read failed:\n\nError: " + str(e)


def generate_keywords(text, filename):
    all_text = (text + ' ' + filename).lower()
    kw_map = {
        '\u5b89\u5168': '\u5b89\u5168',
        '\u98ce\u9669': '\u98ce\u9669\u7ba1\u63a7',
        '\u4f5c\u4e1a\u73b0\u573a': '\u4f5c\u4e1a\u73b0\u573a',
        '\u5b89\u5168\u751f\u4ea7': '\u5b89\u5168\u751f\u4ea7',
        '\u8425\u9500': '\u8425\u9500\u4e13\u4e1a',
        '\u5de5\u4f5c\u89c4\u7a0b': '\u89c4\u7a0b',
        '\u4e1a\u52a1\u6307\u5bfc\u4e66': '\u6307\u5357',
        '\u51c6\u5219': '\u51c6\u5219',
        '\u4e34\u65f6\u4eba\u5458': '\u4eba\u5458\u7ba1\u7406',
        '\u8003\u6838': '\u8003\u6838\u8bc4\u4f30',
        '\u7763\u5bdf': '\u76d1\u7763',
        '\u7ad9\u73ed\u4f1a': '\u7ad9\u73ed\u4f1a',
        '\u515a\u5efa\u9886\u5b89': '\u515a\u5efa',
        '\u98ce\u9669\u8bc4\u4f30': '\u98ce\u9669\u8bc4\u4f30',
        '\u6307\u5f15': '\u4e1a\u52a1\u6307\u5bfc\u4e66',
        '\u7535\u5de5': '\u7535\u6c14\u8bbe\u5907',
        '\u5ba1\u6279': '\u5ba1\u6279\u6d41\u7a0b',
    }
    found = []
    for kw, tag in kw_map.items():
        if kw.lower() in all_text:
            found.append(tag)
    seen = set()
    result = [f for f in found if not (f in seen or seen.add(f))]
    return result[:10] if result else ['\u666e\u901a\u6587\u6863']


def extract_metadata_from_pdf(file_path, text):
    metadata = {
        'document_code': '',
        'issuing_authority': '',
        'issue_date': extract_date_from_path(file_path),
        'level': '',
    }

    # Extract document number (e.g. 广电安[2025]21号)
    pat_code = r'([A-Za-z]+\u5b89\u89c4[\uff08\(]\d{4}[\uff09>]\d*?\u53f7)'
    codes = re.findall(pat_code, text[:500])
    if codes:
        metadata['document_code'] = codes[0].strip()

    # Extract issuing authority
    pat_unit = r'(SouthGrid|ChinaSouthernGrid|\u4e2d\u56fd\u5357\u65b9\u7535\u7f51|\u5e7f\u4e1c\u7535\u7f51|\u4e1c\u839e)'
    units = re.findall(pat_unit, text[:1000])
    text_lower = (text + file_path.name).lower()
    if '\u4e2d\u56fd\u5357\u65b9\u7535\u7f51' in text_lower:
        metadata['issuing_authority'] = 'grid company'
    elif '\u5e7f\u4e1c\u7535\u7f51' in str(units).lower():
        metadata['issuing_authority'] = 'provincial company (Guangdong)'
    elif '\u4e1c\u839e' in text_lower:
        metadata['issuing_authority'] = 'municipal bureau (Dongguan)'

    # Extract document code from filename
    filename_text = file_path.name
    code_pat = r'([A-Za-z]+\u5b89\u89c4[\uff08\(]?\d{4}[\uff09>]?[\d]*?[\u53f7])'
    codes_file = re.findall(code_pat, filename_text)
    if not metadata['document_code'] and codes_file:
        metadata['document_code'] = codes_file[0].strip()

    # Extract date from path
    pat_date = r'(\d{8})'
    dates_file = re.findall(pat_date, file_path.parent.name + '_' + filename_text)
    if not metadata['issue_date'] and dates_file:
        d = dates_file[0]
        try:
            metadata['issue_date'] = f"{d[0:4]}-{d[4:6]}-{d[6:8]}"
        except Exception:
            pass

    return metadata


def process_single_file(file_path, level_dir):
    ext = file_path.suffix.lower()
    print(f"[{file_path.name[:60]}] processing...", flush=True)

    if ext in ['.docx', '.doc']:
        content = extract_docx_content(file_path)
    elif ext == '.pdf':
        content = extract_pdf_content(file_path)
    elif ext in ['.xlsx', '.xls']:
        content = extract_xlsx_content(file_path)
    elif ext == '.zip':
        content = extract_zip_content(file_path)
    else:
        print(f"  [SKIP] unsupported format: {ext}", flush=True)
        return None

    cleaned_content = clean_text(content)
    metadata = extract_metadata_from_pdf(file_path, content + file_path.name)
    metadata['level'] = level_dir
    metadata['file_name'] = file_path.name
    metadata['file_size_kb'] = round(file_path.stat().st_size / 1024, 1)

    keywords = generate_keywords(content, file_path.name)

    md_filename = extract_filename_clean(file_path) + '.md'
    output_path = OUTPUT_DIR / level_dir / md_filename

    # Avoid overwriting same-named files from different subdirs
    if output_path.exists():
        import hashlib
        digest = hashlib.md5(str(file_path).encode()).hexdigest()[:6]
        output_path = output_path.with_name(f"{output_path.stem}_{digest}.md")

    md_content = f"""# {metadata['document_code'] or file_path.stem.replace('_-_20', '-20').replace('__-_20', '-20')}

**Metadata**
| Item | Content |
|------|---------|
| **Level** | {level_dir} |
| **Issue Date** | {metadata['issue_date'] or 'N/A'} |
| **Source Dir** | {file_path.parent.name} |
| **Original File** | `{file_path.name}` |
| **File Size** | {metadata['file_size_kb']} KB |

---

{cleaned_content}

---

> *Auto-extracted by convert_to_md.py on {datetime.now().strftime('%Y-%m-%d %H:%M')}*
"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(md_content)

    return {
        'level': level_dir,
        'path': str(output_path),
        'filename': md_filename,
        'original_file': file_path.name,
        'document_code': metadata.get('document_code', ''),
        'issue_date': metadata.get('issue_date', ''),
        'issuing_authority': metadata.get('issuing_authority', ''),
        'keywords': keywords,
        'content_preview': (cleaned_content[:200] + '...') if len(cleaned_content) > 200 else cleaned_content.replace('\n', ' '),
        'has_error': 'failed' in content[:20].lower() or 'error' in content[:20].lower(),
        'file_size_kb': metadata['file_size_kb'],
    }


def get_all_files(base_dir):
    files = []
    for level_name in ['\u7f51\u516c\u53f8', '\u7701\u516c\u53f8', '\u5730\u5e02\u5c40']:
        level_path = base_dir / level_name
        if not level_path.exists():
            print(f"[WARN] Directory missing: {level_path}", flush=True)
            continue
        for root, dirs, filenames in os.walk(level_path):
            root_path = Path(root)
            for filename in sorted(filenames):
                file_path = root_path / filename
                if filename.startswith('.'):
                    continue
                ext = file_path.suffix.lower()
                valid_exts = {'.pdf', '.docx', '.doc', '.xlsx', '.xls', '.zip'}
                if ext in valid_exts:
                    files.append(file_path)
    return files


def create_index(index_entries, base_dir):
    by_level = {}
    for entry in index_entries:
        level = entry['level']
        if level not in by_level:
            by_level[level] = []
        by_level[level].append(entry)

    total_files = len(index_entries)
    error_files = sum(1 for e in index_entries if e.get('has_error', False))
    success_files = total_files - error_files

    total_time = datetime.now().strftime('%Y-%m-%d %H:%M')

    # Build table rows helper
    def level_rows(lvl):
        entries = sorted(by_level.get(lvl, []), key=lambda e: e.get('issue_date', ''))
        row_num = 0
        lines = []
        for entry in entries:
            row_num += 1
            doc_code = f"`{entry['document_code']}`" if entry['document_code'] else '`N/A`'
            date = (entry.get('issue_date') or 'N/A')[:7]
            fname = entry['original_file'][:50] + ('...' if len(entry['original_file']) > 50 else '')
            link = f"[{fname}]({entry['path']})"
            kw_str = ', '.join(entry.get('keywords', [])[:3]) or 'N/A'
            lines.append(f"| {row_num} | {doc_code} | {date} | {link} | {kw_str} |")
        return '\n'.join(lines) if lines else '| N/A | N/A | N/A | N/A | N/A |'

    # Build summary table
    level_names = ['\u7f51\u516c\u53f8', '\u7701\u516c\u53f8', '\u5730\u5e02\u5c40']
    level_labels = {
        '\u7f51\u516c\u53f8': 'Grid Company (China Southern Grid)',
        '\u7701\u516c\u53f8': 'Provincial Company (Guangdong)',
        '\u5730\u5e02\u5c40': 'Municipal Bureau (Dongguan)',
    }

    # Build the index.md content
    md_parts = []
    md_parts.append(f"# Document Knowledge Index\n")
    md_parts.append(f"\n**Generated**: {total_time}\n\n")
    md_parts.append(f"> All PDF/DOCX/XLSX files from `file_docs/` are converted to Markdown for cross-reference and knowledge analysis.\n\n")

    # Stats table
    md_parts.append("## Statistics\n\n")
    md_parts.append("| Level | Successful | Failed | Total |\n|------|-----------|-------|-------|")
    for lvl in level_names:
        count = len(by_level.get(lvl, []))
        err = sum(1 for e in by_level.get(lvl, []) if e.get('has_error'))
        md_parts.append(f"| {level_labels[lvl]} | {count - err} | {err} | {count} |")
    md_parts.append(f"\n| **Total** | **{success_files}** | **{error_files}** | **{total_files}** |\n\n")

    # Directory structure
    md_parts.append("## Directory Structure\n\n```\nfile_docs/\n+-- index.md            <-- this file\n+-- index.json          <-- machine-readable metadata\n")
    for lvl in level_names:
        n = len(by_level.get(lvl, []))
        label = level_labels[lvl].split('(')[-1].replace(')', '') if '(' in level_labels[lvl] else level_labels[lvl]
        md_parts.append(f"+-- {lvl}/               <-- {n} documents\n")
    md_parts.append("```\n")

    # Per-level sections
    for lvl in level_names:
        entries = by_level.get(lvl, [])
        label = level_labels[lvl]
        md_parts.append(f"## {label}\n\n")
        md_parts.append(f"**{len(entries)}** documents.\n\n")
        md_parts.append("| # | Doc Code | Date | File Name | Keywords |\n|--|----------|------|-----------|----------|\n")
        md_parts.append(level_rows(lvl))
        md_parts.append("\n")

    index_md = '\n'.join(md_parts)

    # Write files
    with open(OUTPUT_DIR / 'index.md', 'w', encoding='utf-8') as f:
        f.write(index_md)

    export = {
        'metadata': {
            'created_at': total_time,
            'total_files': total_files,
            'successful': success_files,
            'failed': error_files,
            'levels': level_names,
            'keywords_summary': list(set(
                kw
                for entries in by_level.values()
                for e in entries
                for kw in e.get('keywords', [])
            )),
        },
        'documents': index_entries,
    }

    with open(OUTPUT_DIR / 'index.json', 'w', encoding='utf-8') as f:
        json.dump(export, f, ensure_ascii=False, indent=2)

    print(f"\nIndex files generated:")
    print(f"   index.md -> {OUTPUT_DIR}/index.md")
    print(f"   index.json -> {OUTPUT_DIR}/index.json")


def main():
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

    print("=" * 60)
    print(" Starting document knowledgebase conversion")
    print("=" * 60)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for level in ['\u7f51\u516c\u53f8', '\u7701\u516c\u53f8', '\u5730\u5e02\u5c40']:
        (OUTPUT_DIR / level).mkdir(parents=True, exist_ok=True)

    all_files = get_all_files(BASE_DIR)
    if not all_files:
        print("No valid files found!")
        return

    print(f"\nFound {len(all_files)} files to process\n")

    ext_counts = {}
    for f in all_files:
        ext = f.suffix.lower()
        ext_counts[ext] = ext_counts.get(ext, 0) + 1

    print("File type distribution:")
    for ext, count in sorted(ext_counts.items(), key=lambda x: -x[1]):
        print(f"   {ext}: {count}")

    sep = '=' * 60
    print(f"\n{sep}\nProcessing...\n{sep}")

    total = len(all_files)
    results = []

    for i, file_path in enumerate(all_files):
        level_dir = '\u7f51\u516c\u53f8' if '\u7f51\u516c\u53f8' in str(file_path) else '\u7701\u516c\u53f8' if '\u7701\u516c\u53f8' in str(file_path) else 'Municipal'
        prefix = f"[{i+1}/{total}]"
        print(f"\n{prefix} {file_path.name[:60]}", flush=True)
        entry = process_single_file(file_path, level_dir)
        if entry:
            results.append(entry)

    create_index(results, BASE_DIR)

    final_sep = '=' * 60
    print(f"\n\n{final_sep}\nConvert complete!\n{final_sep}")

    success = sum(1 for r in results if not r.get('has_error', False))
    error = sum(1 for r in results if r.get('has_error', False))

    print(f"Total: {len(results)} documents")
    print(f"  Success: {success}")
    print(f"  Failed/extract-errored: {error}\n")

    md_files = list(OUTPUT_DIR.rglob('*.md'))[2:]
    print("Generated Markdown files:")
    for level in ['\u7f51\u516c\u53f8', '\u7701\u516c\u53f8', '\u5730\u5e02\u5c40']:
        level_md = [f for f in md_files if level in str(f)]
        if level_md:
            print(f"\n### {level}")
            for f in sorted(level_md)[:10]:
                rel = str(f.relative_to(OUTPUT_DIR))
                fname_only = os.path.basename(str(rel))
                print(f"   - {fname_only[:70]}")
            if len(level_md) > 10:
                print(f"   ... and {len(level_md)-10} more files")


if __name__ == '__main__':
    main()
