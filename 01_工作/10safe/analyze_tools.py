from markitdown import MarkItDown
import re

md = MarkItDown()

# Key documents to convert and analyze
doc_paths = [
    "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/文件制度/网公司/20230105《中国南方电网有限责任公司电力安全工作规程》（2022版）/《中国南方电网有限责任公司电力安全工作规程第3部分：配电部分》1.docx",
    "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/文件制度/网公司/20241220关于进一步加强近期营销现场作业安全管理的通知/杂件收文-2024-5867 中国南方电网有限责任公司市场营销事故隐患排查治理工作指引（试行版）-附件.docx",
    "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/file_docs/地市局/20240511关于印发2024年东莞供电局营销现场作业风险管控业务指导书的通知/东电市部〔2024〕17号 2024年东莞供电局营销现场作业风险管控业务指导书-附件/2024年东莞供电局营销现场作业风险管控业务指导书/附录7：营销班组生产工器具配置要求.docx",
    "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/file_docs/地市局/20240511关于印发2024年东莞供电局营销现场作业风险管控业务指导书的通知/东电市部〔2024〕17号 2024年东莞供电局营销现场作业风险管控业务指导书-附件/2024年东莞供电局营销现场作业风险管控业务指导书/附录：典型作业场景标签目录.xls",
    "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/file_docs/地市局/附录9：营销现场作业安全分层级管控及到位标准.md",
]

results = {}
for dp in doc_paths:
    try:
        result = md.convert(dp)
        text = result.text_content if hasattr(result, 'text_content') else str(result) or ''
        results[dp.split('/')[-1][:80]] = text[:50000]  # large chunks
    except Exception as e:
        results[dp.split('/')[-1][:80]] = f"ERROR: {e}"

# Now search each result for key terms and extract context
key_terms = ['电动工器具', '手持电动工具', '螺丝刀', '电动扳手', '电动起子', '活线工具', '带电作业']

for name, text in results.items():
    print(f"\n{'='*100}")
    print(f"FILE: {name}")
    print('='*100)
    
    for term in key_terms:
        pattern = f'(.{{0,200}}{re.escape(term)}.{{0,300}})'
        matches = re.findall(pattern, text, re.DOTALL)
        if matches:
            print(f"\n>>> KEYWORD: [{term}] ({len(matches)} hits)")
            for i, m in enumerate(matches[:5]):  # first 5 per keyword
                cleaned = ' '.join(m.replace('\n', ' ').split())[:600]
                print(f"  --- hit {i+1} ---")
                print(f"  {cleaned}")
                print()

print("\n\n=== DONE ===")
print("Now searching for broader tool-related terms across all available content:")

# Also check markdown files that have real content
import os
for root, dirs, files in os.walk('/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/file_docs'):
    level = root.replace('/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/file_docs', '').count(os.sep)
    if level > 2:
        continue
    for fname in files:
        if fname.endswith('.md') and os.path.getsize(os.path.join(root, fname)) > 500:
            fpath = os.path.join(root, fname)
            with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            if any(t in content for t in ['工器具', '电动工具', '手工具']):
                for term in ['工器具', '电动工具', '手工具']:
                    pattern = f'(.{{0,150}}{re.escape(term)}.{{0,200}})'
                    matches = re.findall(pattern, content, re.DOTALL)
                    if matches:
                        relpath = os.path.relpath(fpath, '/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/file_docs')
                        print(f"\nMD FILE ({term}): {relpath}")
                        for m in matches[:3]:
                            cleaned = ' '.join(m.replace('\n', ' ').split())[:500]
                            print(f"  {cleaned}")
                        print()
