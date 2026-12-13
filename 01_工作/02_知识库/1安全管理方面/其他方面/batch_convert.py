#!/usr/bin/env python3
"""
批量文档转换脚本 - 使用 AnyDoc CLI
支持格式：.doc, .docx, .xls, .xlsx, .ppt, .pptx, .pdf(文字), .zip
增量处理，跳过已转化文件，更新索引
"""

import json
import os
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

# 配置
SOURCE_ROOT = Path("/Users/xsx/maseco-notes/maseco-notes/01_工作/公司制度、文件（原文件）")
OUTPUT_ROOT = Path("/Users/xsx/maseco-notes/maseco-notes/01_工作/02_知识库")
INDEX_PATH = OUTPUT_ROOT / "_conversion_index.json"
TEMP_DIR = Path("/tmp/anydoc_convert")

# 支持的格式
ANYDOC_EXTS = {'.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx'}
PDF_EXTS = {'.pdf'}
ZIP_EXTS = {'.zip'}


def load_index():
    """加载现有索引"""
    if INDEX_PATH.exists():
        with open(INDEX_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"source_path": str(SOURCE_ROOT), "files": {}}


def save_index(index):
    """保存索引"""
    with open(INDEX_PATH, 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=2)


def get_output_path(source_rel_path):
    """计算输出路径"""
    # 去掉扩展名，加 .md
    md_name = Path(source_rel_path).stem + '.md'
    return OUTPUT_ROOT / md_name


def convert_anydoc(file_path, output_path):
    """使用 AnyDoc CLI 转换文件"""
    try:
        result = subprocess.run(
            ['anydoc', str(file_path), '-o', str(output_path)],
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            return True, None
        else:
            return False, result.stderr.strip()
    except Exception as e:
        return False, str(e)


def convert_pdf_pymupdf(file_path, output_path):
    """使用 pymupdf 转换 PDF（仅纯文本）"""
    try:
        import pymupdf
        doc = pymupdf.open(str(file_path))
        md_content = []
        for page_num, page in enumerate(doc, 1):
            text = page.get_text()
            if text.strip():
                md_content.append(f"## 第 {page_num} 页\n\n{text}")
        
        output_path.write_text('\n\n'.join(md_content), encoding='utf-8')
        return True, None
    except ImportError:
        return False, "pymupdf 未安装"
    except Exception as e:
        return False, str(e)


def process_zip(zip_path, index):
    """处理 ZIP 文件"""
    results = {"converted": [], "skipped": [], "failed": []}
    
    # 解压到临时目录
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    extract_dir = TEMP_DIR / zip_path.stem
    
    try:
        with zipfile.ZipFile(str(zip_path), 'r') as zf:
            zf.extractall(str(extract_dir))
        
        # 递归处理解压出的文件
        for root, dirs, files in os.walk(extract_dir):
            for fname in files:
                full_path = Path(root) / fname
                rel_path = full_path.relative_to(extract_dir)
                
                # 构造源相对路径（模拟在 zip 内）
                source_rel = f"{zip_path.stem}/{rel_path}"
                
                if source_rel in index['files']:
                    results["skipped"].append(source_rel)
                    continue
                
                ext = full_path.suffix.lower()
                output_path = get_output_path(source_rel)
                
                if ext in ANYDOC_EXTS:
                    success, error = convert_anydoc(full_path, output_path)
                    if success:
                        index['files'][source_rel] = {
                            "md_path": str(output_path.relative_to(Path.home())),
                            "converted_at": datetime.now().isoformat(),
                            "method": f"zip+anydoc:{ext}"
                        }
                        results["converted"].append(source_rel)
                    else:
                        results["failed"].append((source_rel, error))
                
                elif ext in PDF_EXTS:
                    success, error = convert_pdf_pymupdf(full_path, output_path)
                    if success:
                        index['files'][source_rel] = {
                            "md_path": str(output_path.relative_to(Path.home())),
                            "converted_at": datetime.now().isoformat(),
                            "method": "zip+pymupdf"
                        }
                        results["converted"].append(source_rel)
                    else:
                        results["failed"].append((source_rel, error))
    finally:
        # 清理临时目录
        import shutil
        if extract_dir.exists():
            shutil.rmtree(extract_dir, ignore_errors=True)
    
    return results


def process_single_file(file_path, index):
    """处理单个文件"""
    results = {"converted": [], "skipped": [], "failed": []}
    
    source_rel = str(file_path.relative_to(SOURCE_ROOT))
    
    if source_rel in index['files']:
        results["skipped"].append(source_rel)
        return results
    
    ext = file_path.suffix.lower()
    output_path = get_output_path(source_rel)
    
    if ext in ANYDOC_EXTS:
        success, error = convert_anydoc(file_path, output_path)
        if success:
            index['files'][source_rel] = {
                "md_path": str(output_path.relative_to(Path.home())),
                "converted_at": datetime.now().isoformat(),
                "method": f"anydoc:{ext[1:]}"
            }
            results["converted"].append(source_rel)
        else:
            results["failed"].append((source_rel, error))
    
    elif ext in PDF_EXTS:
        success, error = convert_pdf_pymupdf(file_path, output_path)
        if success:
            index['files'][source_rel] = {
                "md_path": str(output_path.relative_to(Path.home())),
                "converted_at": datetime.now().isoformat(),
                "method": "pymupdf"
            }
            results["converted"].append(source_rel)
        else:
            results["failed"].append((source_rel, error))
    
    return results


def main():
    print("=" * 60)
    print("批量文档转换脚本 - AnyDoc")
    print("=" * 60)
    
    # 加载索引
    print(f"\n📖 加载索引: {INDEX_PATH}")
    index = load_index()
    print(f"   现有记录: {len(index['files'])} 条")
    
    # 扫描源目录
    print(f"\n🔍 扫描源目录: {SOURCE_ROOT}")
    all_files = []
    for root, dirs, files in os.walk(SOURCE_ROOT):
        for fname in files:
            # 跳过 Excel/Word 临时文件 (~$ 开头)
            if fname.startswith('~$'):
                continue
            full_path = Path(root) / fname
            ext = full_path.suffix.lower()
            if ext in ANYDOC_EXTS or ext in PDF_EXTS or ext in ZIP_EXTS:
                all_files.append(full_path)
    
    print(f"   找到 {len(all_files)} 个待处理文件")
    
    # 分类统计
    by_ext = {}
    for f in all_files:
        ext = f.suffix.lower()
        by_ext[ext] = by_ext.get(ext, 0) + 1
    print(f"   分布: {dict(sorted(by_ext.items()))}")
    
    # 处理文件
    print(f"\n⚙️  开始处理...")
    total_converted = 0
    total_skipped = 0
    total_failed = 0
    
    for file_path in all_files:
        ext = file_path.suffix.lower()
        
        if ext in ZIP_EXTS:
            results = process_zip(file_path, index)
        else:
            results = process_single_file(file_path, index)
        
        total_converted += len(results["converted"])
        total_skipped += len(results["skipped"])
        total_failed += len(results["failed"])
        
        # 显示进度
        if results["converted"]:
            print(f"  ✅ {results['converted'][-1].split('/')[-1][:30]}...")
        if results["failed"]:
            for rel, err in results["failed"]:
                print(f"  ❌ {rel.split('/')[-1][:30]}...: {err[:50]}")
    
    # 保存索引
    print(f"\n💾 保存索引...")
    save_index(index)
    
    # 输出报告
    print("\n" + "=" * 60)
    print("转换报告")
    print("=" * 60)
    print(f"  ✅ 已转换: {total_converted} 个")
    print(f"  ⏭️  已跳过: {total_skipped} 个（已存在）")
    print(f"  ❌ 失败: {total_failed} 个")
    print(f"\n  总索引记录: {len(index['files'])} 条")
    print("=" * 60)


if __name__ == "__main__":
    main()
