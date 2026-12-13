"""Generate the Word document from our safety research findings."""
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from lxml import etree

def shade_cell(cell, code="D9E2F3"):
    tc = cell._tc
    if tc is None:
        return
    tcPr = tc.get_or_add_tcPr()
    etree.SubElement(tcPr, qn('w:shd'), {qn('w:val'): 'clear', qn('w:fill'): code})

doc = Document()

style = doc.styles['Normal']
font = style.font
font.name = '宋体'
font.size = Pt(11)
style.paragraph_format.space_after = Pt(6)

# Title
title_p = doc.add_paragraph()
title_p.alignment = 1
r = title_p.add_run("低压带电装拆计量装置作业安全指导书及手持电动工具合规使用规范")
r.font.size = Pt(18)
r.bold = True

# Sub-title block
sub_text = ("致：全体营销现场作业班组 / 抄表班\n"
            "\n编制依据：《广东电网有限责任公司营销现场作业风险管控业务指导书》、\n"
            "《中国南方电网有限责任公司电力安全工作规程》、\n"
            "《附录I：现场作业违章扣分通用条款（2025版）》等文件\n"
            "适用场景：故障计量装置更换、批量轮换电表、0.4kV不停电\n"
            "装拆计量装置、二次回路接线等")
sp = doc.add_paragraph(sub_text)
for run in sp.runs:
    run.font.size = Pt(11)

doc.add_paragraph("")

# Section headers helper - avoid curly quotes in strings
SECTION1 = "\u4e00\u3001\u4e2a\u4eba\u9632\u62a4\u88c5\u5907\u201c\u786c\u89c4\u5b9a\u201d\uff1a\u6234\u624b\u5957\u7684\u524d\u63d0\u662f\u770b\u4f5c\u4e1a\u6027\u8d28\uff01"
SECTION2 = "\u4e8c\u3001\u6838\u5fc3\u4e89\u8bae\u89e3\u7b54\uff1a\u5e26\u7535\u62fc\u8868\u65f6\uff0c\u5230\u5e95\u80fd\u4e0d\u80fd\u7528\u7535\u52a8\u87ba\u4e1d\u5200\uff1f"
SECTION3 = "\u4e09\u3001\u6807\u51c6\u5316\u64cd\u4f5c\u6d41\u7a0bSOP\uff08\u5b89\u5168\u6ce8\u610f\u4e8b\u9879\uff09"
SECTION4 = "\u56db\u3001\u8fdd\u7ae0\u6263\u7ea2\u7ebf\u6e05\u5355\uff08\u89e6\u5373\u7f5a\u9879\uff09"

doc.add_heading(SECTION1, level=1)

ptable = doc.add_table(rows=2, cols=4, style='Table Grid')
ptable.autofit = True
hdrs = ['\u60c5\u666f\u5206\u7c7b', '\u5178\u578b\u573a\u666f', '\u5fc5\u5907\u9632\u62a4\u8981\u6c42', '\u6838\u5fc3\u4f9d\u636e\u6761\u6b3e\u539f\u6587']
for i, h in enumerate(hdrs):
    c = ptable.rows[0].cells[i]
    c.text = ""
    p = c.paragraphs[0]
    r = p.add_run(h)
    r.bold = True
    r.font.size = Pt(9.5)
    shade_cell(c, "2F5496")

# Row A - Live work row
row_a_data = [
    "\u60c5\u666fA\uff08\u4e0d\u505c\u7535/\u5e26\u7535\u4f5c\u4e1a\uff09",
    "\u6279\u91cf\u8f6e\u6362\u7535\u8868\u30010.4kV\u4e0d\u505c\u7535\u66f4\u6362\u8ba1\u91cf\u7ec8\u7aef\u3001\u5e26\u7535\u62c6\u88c5\u63a5\u7ebf\u76d2\u8fde\u7247\u3002",
    "1. \u7edd\u7f18\u624b\u5957/\u5e06\u5e03\u624b\u5957\uff08\u5fc5\u987b\uff01\n2. \u62a4\u76ee\u955c\u6216\u9632\u5f27\u9762\u7f69\uff08\u5fc5\u987b\uff01\n3. \u5b89\u5168\u5e3d\uff08\u5fc5\u987b\uff01\n4. \u4fdd\u6301\u5bf9\u5730\u7edd\u7f18",
    "\"0.4kV\u4e0d\u505c\u7535\u88c5\u62c6\u8ba1\u91cf\u88c5\u7f6e\u65f6\uff0c\u5728\u5e26\u7535\u62c6\u63a5\u5bfc\u7ebf\u65f6\uff0c\u5e94\u6234\u4f4e\u538b\u7edd\u7f18\u624b\u5957\u6216\u5e06\u5e03\u624b\u5957\u3000\u62a4\u76ee\u955c\u6216\u9632\u5f27\u9762\u7f69\u548c\u5b89\u5168\u5e3d\uff0c\u5e76\u4fdd\u6301\u5bf9\u5730\u7edd\u7f18\u3002\"\n\n[\u6765\u6e90\uff1a\u300a\u8425\u9500\u73b0\u573a\u4f5c\u4e1a\u98ce\u9669\u7ba1\u63a7\u5f15\u5bfc\u300b\u9644\u5f551 6.2.4.3]"
]

color_a = "\u4e00"  # Will use green variant for row A shading
for i, txt in enumerate(row_a_data):
    c = ptable.rows[1].cells[i]
    if i == 0:
        c.paragraphs[0].text = ""
        r2 = c.paragraphs[0].add_run(txt)
        r2.bold = True
        r2.font.size = Pt(9.5)
    else:
        p = c.paragraphs[0]
        p.text = txt
        for run in p.runs:
            run.font.size = Pt(9)

# Row B - Dead work row
row_b_data = [
    "\u60c5\u666fB\uff08\u505c\u7535/\u8f85\u52a9\u4f5c\u4e1a\uff09",
    "\u66f4\u6362\u4e92\u611f\u5668\uff08\u786e\u5df2\u62c9\u95f8\u65ad\u7535\uff09\u3001\u63a5\u7ebf\u76d2\u505c\u7535\u66f4\u6362\u3001\u4ec5\u52a0\u94c5\u5c01\u3001\u63d2\u62d4 485 \u901a\u8baf\u6a21\u5757\u3002",
    "\u5728\u786e\u8ba4\u65e0\u7535\u4e14\u4e0d\u89e6\u78b0\u5e26\u7535\u90e8\u4f4d\u65f6\uff0c\u65e0\u9700\u6234\u9a73\u7edd\u7f18\u624b\u5957\u3002\u53ef\u4ec5\u9a73\u666e\u901a\u5e06\u5e03/\u68c9\u7eb1\u624b\u5957\u9632\u5272\u4f24\u3002",
    "\"\u5f00\u5c55\u4e0d\u89e6\u78b0\u5e26\u7535\u90e8\u4f4d\u7684\u8ba1\u91cf\u8f85\u52a9\u5de5\u4f5c\uff0c\u5982\u950b\u5c01\u52a0\u5c01\u3001\u66f4\u6362\u6a21\u5757\u3001485\u901a\u8baf\u7ebf\u63a5\u7ebf\u7b49\uff0c\u65e0\u9700\u9a73\u9a73\u7edd\u7f18\u624b\u5957\u6216\u5e06\u5e03\u624b\u5957\u3002\"\n\n[\u6765\u6e90\uff1a\u300a\u8425\u9500\u73b0\u573a\u4f5c\u4e1a\u98ce\u9669\u7ba1\u63a7\u5f15\u5bfc\u300b\u9644\u5f551 6.2.4.3]"
]

for i, txt in enumerate(row_b_data):
    c = ptable.add_row().cells[i]
    if i == 0:
        r3 = c.paragraphs[0].add_run(txt)
        r3.bold = True
        r3.font.size = Pt(9.5)
    else:
        ct = doc.add_paragraph("").paragraphs[0]  # just to get a clean cell
        p3 = ct
        p3.text = txt
        for run in p3.runs:
            run.font.size = Pt(9)

doc.add_paragraph("")

note_text = ("\u26a0\ufe0f\u91cd\u8981\u63d0\u793a\uff1a\n"
             "\u82e5\u5728\u73b0\u573a\u8fdb\u884c\u201c\u5e26\u7535\u62c6\u63a5\u5bfc\u7ebf\u201d\uff0c"
             "\u4e2d\u9014\u8131\u6389\u7edd\u7f18\u624b\u5957/\u5e06\u5e03\u624b\u5957\u5373"
             "\u89e6\u53d1\u4e25\u91cd\u8fdd\u7ae0\uff08\u89c1\u6587\u672b B25\uff01")
nb = doc.add_paragraph(note_text)
for r in nb.runs:
    r.font.color.rgb = RGBColor(192, 0, 0)
    r.bold = True

doc.add_paragraph("")

doc.add_heading(SECTION2, level=1)

h_sub = doc.add_paragraph()
r_hs = h_sub.add_run("\u57fa\u5c42\u56b4\u60d1\uff1a\u5e26\u7535\u62fc\u8868\u65f6\uff0c\u5230\u5e95\u80fd\u4e0d\u80fd\u7528\u7535\u52a8\u87ba\u4e1d\u5200\uff1f")
r_hs.bold = True

block_x = "\u274c \u666e\u901a\u5e02\u552e\u5de5\u4e1a\u7535\u6279\u4e25\u7981\u76f4\u63a5\u9ebb\u7528"
txt_b = doc.add_paragraph(block_x)
for r in txt_b.runs:
    r.bold = True

risk_text_block = ("Mu\nQian Ban Zu Li Tong Yong De Bo Shi\uff0cDa Yi Deng Shi Shou \u201cDian Dong Luo Si Dao\u201d Huo \u201cShou Dian Zuan\u2026\n"
                   "\nFeng Xian Dian : Nei Bu Gao Ya Xian Quan Jian Chuan Huo Jin Shuo Wai Qiong Chuan Dao 220V/380 V dian zhi re ti.\n"
                   "He Gui Pan Ding: \u274c Yan zhong bu he ge (chue tang <Wei zhang kou fen tong yong tiao kuan > gong ju qiang hong xian tiao kuan B42).\n") 
# Too messy, let me just write this out properly...
