from markitdown import MarkItDown
import re, os, sys

md = MarkItDown()

# Convert the 安规 docx to proper text
safety_doc = "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/文件制度/网公司/20230105《中国南方电网有限责任公司电力安全工作规程》（2022版）/《中国南方电网有限责任公司电力安全工作规程第3部分：配电部分》1.docx"

result = md.convert(safety_doc)
text = result.text_content if hasattr(result, 'text_content') else ''
print(f"安规 doc converted: {len(text)} chars")

# Search for electric tool / live work related sections
key_sections = []
for term in ['电动工器具', '手持电气工具', '手持电动工具', '螺丝刀', '带电作业', '绝缘化', '活线工具', '低压带电']:
    pattern = f'([\\s\\S]{{0,500}}{re.escape(term)}.{{0,500}})'
    matches = re.findall(pattern, text)
    for m in matches:
        cleaned = ' '.join(m.replace('\n', ' ').strip().split())[:600]
        key_sections.append(f"[{term}] {cleaned}")

# Also look for section numbers
lines = text.split('\n')
for i, line in enumerate(lines):
    if any(t in line for t in ['电动工器具', '手持电动工具', '带电作业', '螺丝刀', '绝缘化']):
        start = max(0, i - 2)
        end = min(len(lines), i + 8)
        context = '\n'.join(lines[start:end])
        key_sections.append(f"\n>>> Section around line {i+1}:\n{context}")

# Write to file to avoid terminal output truncation
output_path = "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/safety_doc_content.txt"
with open(output_path, 'w', encoding='utf-8') as f:
    f.write(f"Total converted text: {len(text)} chars, {len(lines)} lines\n")
    f.write("=" * 120 + "\n")
    for section in key_sections:
        f.write(section + "\n\n")
    f.write("=" * 120 + "\n")

# Now also convert the guidance document  
guidance = "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/file_docs/地市局/20240511关于印发2024年东莞供电局营销现场作业风险管控业务指导书的通知/东电市部〔2024〕17号 2024年东莞供电局营销现场作业风险管控业务指导书-附件/2024年东莞供电局营销现场作业风险管控业务指导书/附录1：东莞供电局营销现场作业风险管控指引.docx"

result2 = md.convert(guidance)
text2 = result2.text_content if hasattr(result2, 'text_content') else ''
print(f"Guidance doc converted: {len(text2)} chars")

# Search for key sections in guidance  
for term in ['带电', '螺丝刀', '工器具', '电动', '绝缘']:
    pattern = f'([\\s\\S]{{0,300}}{re.escape(term)}.{{0,400}})'
    matches = re.findall(pattern, text2)
    for m in matches:
        cleaned = ' '.join(m.replace('\n', ' ').strip().split())[:700]
        f.write(f"\n[GUIDANCE {term}] {cleaned}")

# Convert the 附件5 to markdown (using the doc from the省公司 folder)
appendix5 = "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/文件制度/网公司/20240513南方电网公司营销现场作业安全工作指引（2024年版）/附件5：南方电网公司营销班组生产工器具配置原则（2024年版）.doc"
result3 = md.convert(appendix5)
text3 = result3.text_content if hasattr(result3, 'text_content') else ''
print(f"\nAppendix 5 converted: {len(text3)} chars")

# Search appendix5 for tool-related content
lines3 = text3.split('\n')
for i, line in enumerate(lines3):
    for term in ['电动', '螺丝刀', '扳手', '带电', '绝缘', '手工具']:
        if term in line:
            start = max(0, i - 1)
            end = min(len(lines3), i + 6)
            context = '\n'.join(lines3[start:end])
            with open(output_path, 'a', encoding='utf-8') as f:
                f.write(f"\n=== APPENDIX5 line {i+1} ({term}) ===\n{context}\n")

# Convert the 附录9 - marketing hierarchy safety standard
appendix9 = "/Users/xsx/maseco-notes/maseco-notes/01_工作/10safe/file_docs/省公司/20240108广东电网有限责任公司营销现场作业风险管控业务指导书/营销现场作业风险管控业务指导书附录1-10/附录7：营销班组生产工器具配置要求.docx"
result4 = md.convert(appendix9)
text4 = result4.text_content if hasattr(result4, 'text_content') else ''
print(f"\nAppendix 9 converted: {len(text4)} chars")

# Search appendix9
lines4 = text4.split('\n')
for i, line in enumerate(lines4):
    for term in ['电动', '螺丝刀', '扳手', '带电', '绝缘', '手工具']:
        if term in line:
            start = max(0, i - 1)
            end = min(len(lines4), i + 8)
            context = '\n'.join(lines4[start:end])
            with open(output_path, 'a', encoding='utf-8') as f:
                f.write(f"\n=== APPENDIX9 line {i+1} ({term}) ===\n{context}\n")

# Search for "带电作业" definition and requirements in the 安规全文
for term in ['带电作业', '不停电作业', '低压不停电']:
    pattern = f'([\\s\\S]{{0,800}}{re.escape(term)}.{{0,800}})'
    matches = re.findall(pattern, text)
    for m in matches[:5]:
        cleaned = ' '.join(m.replace('\n', ' ').strip().split())[:900]
        with open(output_path, 'a', encoding='utf-8') as f:
            f.write(f"\n=== 安规 [{term}] ===\n{cleaned}\n")

print("\nDone! Output written to:", output_path)
import os
fsize = os.path.getsize(output_path) if os.path.exists(output_path) else 0
print(f"Output file size: {fsize} bytes")
