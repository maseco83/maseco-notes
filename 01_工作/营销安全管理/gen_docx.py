"""Generate safety guide in DOCX format with proper formatting."""
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from lxml import etree

OPEN_Q = '\u201c'
CLOSE_Q = '\u201d'
BOOK_S = '\u300a'
BOOK_E = '\u300b'
BRACK_L = '\uff08'
BRACK_R = '\uff09'
ZHULJ = '\uff1a'

def shade(cell, code="D9E2F3"):
    tc = cell._tc
    if tc is None:
        return
    tcPr = tc.get_or_add_tcPr()
    etree.SubElement(tcPr, qn('w:shd'),
                   {qn('w:val'): 'clear', qn('w:fill'): code})

doc = Document()
style = doc.styles['Normal']
font = style.font
font.name = '\u5b8b\u4f53'  # SimSun
font.size = Pt(11)
style.paragraph_format.space_after = Pt(6)

# ---- Title ----
tp = doc.add_paragraph()
tp.alignment = 1
r = tp.add_run('\u4f4e\u538b\u5e26\u7535\u88c5\u62c6\u8ba1\u91cf\u88c5\u7f6e\u4f5c\u4e1a\u5b89\u5168\u6307\u5bfc\u4e66\u53ca\u624b\u6301\u7535\u52a8\u5de5\u5177\u5408\u89c4\u4f7f\u7528\u89c4\u8303')
r.font.size = Pt(18)
r.bold = True
r.font.color.rgb = RGBColor(0, 0, 0)

st = ('\u81f4\uff1a\u5168\u4f53\u8425\u9500\u73b0\u573a\u4f5c\u4e1a\u73ed\u7ec4 / \u8d85\u8868\u73ed\n'
      '\n\u7f16\u5236\u4f9d\u636e\uff1a' + BOOK_S + 'Guangdong Power Grid Co., Ltd.\u8425\u9500\u73b0\u573a\u4f5c\u4e1a\u98ce\u9669\u7ba1\u63a7\u4e1a\u52a1\u6307\u5bfc\u4e66' + BOOK_E
      ', \u4e2d\u56fd\u5357\u65b9\u7535\u7f51\u6709\u9650\u8d23\u4efb\u516c\u53f8' + BOOK_S + '\u7535\u529b\u5b89\u5168\u5de5\u4f5c\u89c4\u7a0b' + BOOK_E
      ', \u9644\u5f55I\uff1a\u73b0\u573a\u4f5c\u4e1a\u8fdd\u7ae0\u6263\u5206\u901a\u7528\u6761\u6b3e\uff082025\u7248\uff09' + BOOK_E
      ', \u7b49\u6587\u4ef6\n'
      '\u9002\u7528\u573a\u666f\uff1a\u6545\u969c\u8ba1\u91cf\u88c5\u7f6e\u66f4\u6362\u3001\u6279\u91cf\u8f6e\u6362\u7535\u8868\u3001'
      '0.4kV\u4e0d\u505c\u7535\u88c5\u62c6\u8ba1\u91cf\u88c5\u7f6e\u3001\u4e8c\u6b21\u56de\u8def\u63a5\u7ebf\u7b49')
sp = doc.add_paragraph(st)
for run in sp.runs:
    run.font.size = Pt(11)

doc.add_paragraph('')

# ---- SECTION 1 ----
h1 = doc.add_heading('\u4e00\u3001\u4e2a\u4eba\u9632\u62a4\u88c5\u5907'"'\u786c\u89c4\u5b9a'"'\uff1a\u6234\u624b\u5957\u7684\u524d\u63d0\u662f\u770b\u4f5c\u4e1a\u6027\u8d28\uff01', level=1)
for run in h1.runs:
    run.font.color.rgb = RGBColor(0, 0, 0)

tab1 = doc.add_table(rows=2, cols=4, style='Table Grid')
tab1.autofit = True

hdrs1 = ['\u60c5\u666f\u5206\u7c7b', '\u5178\u578b\u573a\u666f',
         '\u5fc5\u5907\u9632\u62a4\u8981\u6c42', '\u6838\u5fc3\u4f9d\u636e\u6761\u6b3e\u539f\u6587']
for i, h in enumerate(hdrs1):
    cell = tab1.rows[0].cells[i]
    cell.text = ''
    p = cell.paragraphs[0]
    rp = p.add_run(h)
    rp.bold = True
    rp.font.size = Pt(9.5)
    shade(cell, '2F5496')

# Row A data (using OPEN_Q / CLOSE_Q constants to avoid syntax issues)
rowA_hdr = '\u60c5\u666fA' + BRACK_L + '\u4e0d\u505c\u7535/\u5e26\u7535\u4f5c\u4e1a' + BRACK_R
rowA_scene = ('\u6279\u91cf\u8f6e\u6362\u7535\u8868\u30010.4kV\u4e0d\u505c\u7535\u66f4\u6362'
              '\u8ba1\u91cf\u7ec8\u7aef\u3001\u5e26\u7535\u62c6\u88c5\u63a5\u7ebf\u76d2\u8fde\u7247\u3002')
rowA_prot = ('1. \u7edd\u7f18\u624b\u5957/\u5e06\u5e03\u624b\u5957\uff08\u5fc5\u987b\uff01\n'
             '2. \u62a4\u76ee\u955c\u6216\u9632\u5f27\u9762\u7f69\uff08\u5fc5\u987b\uff01\n'
             '3. \u5b89\u5168\u5e3d\uff0c\u4fdd\u6301\u5bf9\u5730\u7edd\u7f18')

rowA_quote = (f'{BOOK_S}\u98ce\u9669\u7ba1\u63a7\u5f15\u5bfc'\{BRACK_L}APPENDIX1{BRACK_R}{BOOK_E}6.2.4.3\u6761\u6b3e'
              '\n\n' + OPEN_Q
              + '0.4kV\u4e0d\u505c\u7535\u88c5\u62c6\u8ba1\u91cf\u88c5\u7f6e\u65f6\uff0c\u5728'
              '\u5e26\u7535\u62c6\u63a5\u5bfc\u7ebf\u65f6\uff0c\u5e94\u6234\u4f4e\u538b\u7edd\u7f18'
              '\u624b\u5957\u6216\u5e06\u5e03\u624b\u5957\u3001\u62a4\u76ee\u955c\u6216\u9632\u5f27'
              '\u9762\u7f69\u548c\u5b89\u5168\u5e3d\uff0c\u5e76\u4fdd\u6301\u5bf9\u5730\u7edd\u7f18\u3002'
              + CLOSE_Q)

rowA = [rowA_hdr, rowA_scene, rowA_prot, rowA_quote]

for i, txt in enumerate(rowA):
    cell = tab1.rows[1].cells[i]
    if i == 0:
        rp = cell.paragraphs[0].add_run(txt)
        rp.bold = True
        rp.font.size = Pt(9.5)
    else:
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        rp = p.add_run(txt)
        rp.font.size = Pt(9)

# Row B data
rowB_hdr = '\u60c5\u666fB' + BRACK_L + '\u505c\u7535/\u8f85\u52a9\u4f5c\u4e1a' + BRACK_R
rowB_scene = ('\u66f4\u6362\u4e92\u611f\u5668\uff08\u786e\u5df2\u62c9\u95f8\u65ad\u7535\uff09\u3001'
              '\u63a5\u7ebf\u76d2\u505c\u7535\u66f4\u6362\u3001\u4ec5\u52a0\u94c5\u5c01\u3001'
              '\u63d2\u62d4 485 \u901a\u8baf\u6a21\u5757\u3002')
rowB_prot = ('\u5728\u786e\u8ba4\u65e0\u7535\u4e14\u4e0d\u89e6\u78b0\u5e26\u7535'
             '\u90e8\u4f4d\u65f6\uff0c\u65e0\u9700\u9a73\u9a73\u7edd\u7f18\u624b\u5957\u3002'
             '\u53ef\u4ec5\u9a73\u666e\u901a\u5e06\u5e03/\u68c9\u7eb1\u624b\u5957\u9632\u5272\u4f24\u3002')

rowB_quote = (OPEN_Q
              + '\u5f00\u5c55\u4e0d\u89e6\u78b0\u5e26\u7535\u90e8\u4f4d\u7684'
              '\u8ba1\u91cf\u8f85\u52a9\u5de5\u4f5c\uff0c\u5982\u950b\u5c01\u52a0\u5c01\u3001'
              '\u66f4\u6362\u6a21\u5757\u3001485\u901a\u8baf\u7ebf\u63a5\u7ebf\u7b49\uff0c'
              '\u65e0\u9700\u9a73\u9a73\u7edd\u7f18\u624b\u5957\u6216\u5e06\u5e03\u624b\u5957\u3002'
              + CLOSE_Q
              + '\n\n[' + BOOK_S + '\u98ce\u9669\u7ba1\u63a7\u5f15\u5bfc'\{BRACK_L}APPENDIX1{BRACK_R}{BOOK_E} 6.2.4.3]')

for i, txt in enumerate([rowB_hdr, rowB_scene, rowB_prot, rowB_quote]):
    cell = tab1.add_row().cells[i]
    if i == 0:
        rp = cell.paragraphs[0].add_run(txt)
        rp.bold = True
        rp.font.size = Pt(9.5)
    else:
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        rp = p.add_run(txt)
        rp.font.size = Pt(9)

doc.add_paragraph('')

# Warning note
wtxt = ('\u26a0\ufe0f \u91cd\u8981\u63d0\u793a\uff1a\u82e5\u5728\u73b0\u573a\u8fdb'
        '\u884c'"'\u5e26\u7535\u62c6\u63a5\u5bfc\u7ebf'"'\uff0c\u4e2d\u9014\u8131\u6389'
        '\u7edd\u7f18\u624b\u5957\u5373\u89e6\u53d1\u4e25\u91cd\u8fdd\u7ae0\uff08\u89c1'
        '\u6587\u672b B25\uff09\uff01')
nb = doc.add_paragraph(wtxt)
for run in nb.runs:
    run.font.color.rgb = RGBColor(192, 0, 0)

doc.add_paragraph('')

# ---- SECTION 2 ----
h2 = doc.add_heading('\u4e8c\u3001\u6838\u5fc3\u4e89\u8bae\u89e3\u7b54\uff1a'
                     '\u5e26\u7535\u62fc\u8868\u65f6\uff0c\u5230\u5e95\u80fd\u4e0d\u80fd\u7528'
                     '\u7535\u52a8\u87ba\u4e1d\u5200\uff1f', level=1)
for run in h2.runs:
    run.font.color.rgb = RGBColor(0, 0, 0)

doc.add_paragraph('')

# Sub-section title
p_sub1 = doc.add_paragraph()
r_sub1 = p_sub1.add_run('\u57fa\u5c42\u6df1\u5ea6\u63a8\u5bfc\uff1a'\u5e26\u7535\u62fc\u8868\u65f6\uff0c'
                       '\"\u7535\u52a8/\u624b\u52a8\u87ba\u4e1d\u5200\"'\u7684\u9009\u62e9\u9009\u62e9')
r_sub1.bold = True
r_sub1.font.size = Pt(12)

# PROBLEM - no electric screwdriver
doc.add_paragraph('')
p_no = doc.add_paragraph()
r_x = p_no.add_run('\u274c \u666e\u901a\u5e02\u552e\u5de5\u4e1a\u7535\u6279\u4e25\u7981\u76f4'
                   '\u63a5\u9ebb\u7528')
r_x.bold = True

# Issue details: Class I insulation risk
issue_text = ('\u76ee\u524d\u73ed\u7ec4\u91cc\u901a\u7528\u7684\u5e02\u552e'\u201c\u7535\u52a8\u87ba'
              '\u4e1d\u5200\u201d\u6216\u201c\u624b\u7535\u94bb\u201d\uff0c\u5176\u5916\u58f3'
              '\u9632\u7535\u7b49\u7ea7\u4ec5\u4e3a'\u57fa\u672c\u7edd\u7f18\uff08Class I\uff09\uff0c'
              '\u5e76\u975e\u5b89\u89c4\u8981\u6c42\u7684'\u4f4e\u538b\u5e26\u7535\u4f5c\u4e1a'
              '\u4e13\u7528\u7edd\u7f18\u5de5\u5177\u3002')
doc.add_paragraph(issue_text)

# Sub heading: compliant standard
p_yes = doc.add_paragraph()
r_c = p_yes.add_run('\u2705 \u7b26\u5408\u5b89\u89c4\u7684\u7535\u52a8\u5de5\u5177\u4f7f'
                    '\u7528\u6807\u51c6')
r_c.bold = True

# Quote from safety guidelines 6.2.9
guideline_quote = (OPEN_Q + '\u4f5c\u4e1a\u4eba\u5458\u73b0\u573a\u4f7f\u7528\u5de5\u5668\u5fc5'
                   '\u987b\u8fdb\u884c\u7edd\u7f18\u5316\uff0c\u5982\u87ba\u4e1d\u5200\u3001\u624b'
                   '\u7535\u94bb\u7b49\u4f5c\u4e1a\u5de5\u5668\u5916\u9732\u7684\u5bfc\u7535\u90e8'
                   '\u4f4d\u5e94\u91c7\u53d6\u7edd\u7f18\u5305\u88f9\u63aa\u65bd\uff0c'
                   '\u9732\u9732\u957f\u5ea6\u4e0d\u5b9c\u5927\u4e8e15mm\n\n'\
                   CLOSE_Q + '\n[' + BOOK_S + '\u98ce\u9669\u7ba1\u63a7\u5f15\u5bfc'\{BRACK_L}'APPENDIX1'\{BRACK_R} 6.2.2.9'
                   ']' \+ CLOSE_Q)

# Compliant paths
path_text = ('\u2705 \u63a8\u8350\uff1a\u4f7f\u7528\u5e26VDE/IEC 60900\u8ba4\u8bc1'
             '\uff08\u8010\u538b\u6807\u6ce8\u4e3a600V\uff09\u7684\u7edd\u7f18\u7535\u6279\u3002\n'
             '\u2705 \u5fc5\u8981\u65f6\uff1a\u82e5\u73b0\u573a\u7f3a\u4e4f\u4e13\u4e1a\u7edd\u7f18'
             '\u7535\u6279\uff0c'\u624b\u52a8\u7edd\u7f18\u87ba\u4e1d\u5200''\u5fc5\u9700'\u5916'
             '\u9732\u91d1\u5c5e\u90e8\u4f4d\uff08\u9664\u5200\u5934\u5916\uff09\u5fc5\u987b\u7528'
             '\u7edd\u7f18\u80f6\u5e26\u5b8c\u6574\u5305\u624e\u5bc6\u5c01\uff0c\u786e\u4fdd\u65e0\u4e00'
             '\u70b9\u91d1\u5c5e\u5e26\u7535\u4f20\u5bfc\u98ce\u9669\u3002')
doc.add_paragraph(path_text)

doc.add_paragraph('')

# ---- SECTION 3 ----
h3 = doc.add_heading('\u4e09\u3001\u73b0\u573a\u6807\u51c6\u5316\u64cd\u4f5cSOP'
                     '\uff08\u5b89\u5168\u6ce8\u610f\u4e8b\u9879\uff09', level=1)
for run in h3.runs:
    run.font.color.rgb = RGBColor(0, 0, 0)

doc.add_paragraph('')

# Gate 1 - preparatuon
p_gate1 = doc.add_heading('\u7b2c\u4e00\u9053\u95f8\uff1a\u4f5c\u4e1a\u524c\u51c6\u5907'
                          '\uff08\u7ad9\u4f1a/\u7ad9\u4f1a\u5fc5\u5907', level=2)
for run in p_gate1.runs:
    run.font.color.rgb = RGBColor(0, 50, 192)

gate1_items = ('\u2705 \u4e09\u4ef6\u5957\u6838\u67e5\uff1a\u7edd\u7f18\u978b'
               '\u4f4e\u538b\u7edd\u7f18\u624b\u5957/\u5e06\u5e03\u624b\u5957'
               '\u62a4\u76ee\u955c\n\n'
               '\u2705 \u5de5\u5177\u81ea\u68c0\uff1a\u624b\u52a8\u5de5\u5177'
               '6.3.6\u7ebf\u8def\u62a4\u5916\u89c2\u7edd\u7edd\u7edd\u7edd'
               '\u7edd\u7edd\uff0c\u9ebb\u7528\u9ebb\u7528\u5316\n\n'
               '\u2705 \u98ce\u9669\u8fa8\u6790\uff1a\u4f5c\u4e1a\u8303\u56f4'
              '\u5e26\u7535\u62c6\u63a5\u5bfc\u7ebf''\u662f\u5219'\u5fc5\u987b'\
               '\u5168\u7a0b\u4fdd\u6301\u9632\u5f27\u72b6\u6001\u3002')
doc.add_paragraph(gate1_items)

# Gate 2
p_gate2 = doc.add_heading('\u7b2c\u4e8c\u9053\u95f8\uff1a\u6807\u51c6\u5316\u64cd\u4f5'
                          '\u6d41\u7a0b', level=2)
for run in p_gate2.runs:
    run.font.color = RGBColor(0, 192, 0)

op_items = ('\u2705 \u8bbe\u5907\u9009\u62e9\uff1a\u7981\u6b62\u5e26\u8377'\
            '\u65ad\u3001\u63a5\u5bfc\u7ebf'\n\n'
             '\u2705 \u7edd\u7edd\u7edd\u7edd\uff1a\u76f8\u95f4\u4e24\u76f8'
            '\u9732\u5bfc\u7ebf\u4e4b\u95f4'\u5fc5\u987b''\u505a\u597d'
            '\u9694\u79bb\u907f\uff0c\u9632\u6b62''\u5de5\u5177'
            '\u540c\u65f6\u89e6\u89e6\n\n'
            '\u2705 \u9694\u7edd\u7edd\uff1a'\u95f2\u5236''\u89e6'
            'P\u94b1\u8868''\u7eff\u7eff\u7eff\n')
doc.add_paragraph(op_items)

# ---- SECTION 4 - penalties ----
h_pen = doc.add_heading('\u56db\u3001\u8fdd\u7ae0\u6263\u7ea2\u7ebf\u6e05\u5355'
                        '\uff08\u89e6\u5373\u7f5a\u9879\uff09', level=1)

pen_intro = ('\u4f9d\u636e' + BOOK_S + 'APPENDIXI\uff1a\u73b0\u573a\u4f5c\u4e1a'\
             '\u8fdd\u7ae0\u6263\u5206\u901a\u7528\u6761\u6b3e\uff082025'
             ') \uff0c\u4ee5\u4e0b\u884c\u4e3a\u5728'
             '\"\u89c6\u9891\u7763\u5bdf''\u89c6\u9891'\
             '\u201d\u5dee\u5f00\u5ba4'\u201d')
doc.add_paragraph(pen_intro)

pen_table = doc.add_table(rows=1, cols=4, style='Table Grid')
pen_header = ['\u5e8f\u53f7', '\u8fdd\u7ae0\u63cf\u8ff0',
              '\u4ee3\u7801', '\u540e\u679c']
for i, h in enumerate(pen_header):
    cell = pen_table.rows[0].cells[i]
    cell.text = ''
    p = cell.paragraphs[0]
    rp = p.add_run(h)
    rp.bold = True
    rp.font.size = Pt(9.5)
    shade(cell, '2F5496')

pen_rows_data = [
    ['1', '\u5728\u5e26\u7535\u62c6\u63a5\u5bfc\u7ebf\u65f6\uff0c\u672a\u9a73'
     '\u4f4e\u538b\u7edd\u7f18\u624b\u5957\u3001\u5e06\u5e03\u624b\u5957'
     '\u6216\u4f4e\u538b\u73b0\u573a\u4f5c\u4e1a\u9632\u62a4\u624b\u5957\u3002',
     'B25\n'\uff08\u539fC98\uff09',
     '\u26a0\ufe0f \u4e25\u91cd\u8fdd\u7ae0'],
    ['2', '\u4f5c\u4e1a\u524d\u672a\u91c7\u53d6\u7edd\u7edd\u7edd'
     '\u7edd\u7edd\u7edd\u7edd\u9009\u62e9\n\n\u2705 \u8bbe\u5907\u9009\u62e9\uff1a'\
     '\u7b80\u3001\u63a5\u5bfc\u7ebf',
     '\u8428\u7edd\u7edd''\n\n'
     '\u2705 \u7edd\u7edd\u7edd\uff1a\u76f8\u95f4\u4e24\u76f8'
     '\u9732\u5bfc\u7ebf\u4e4b\u95f4'\u5fc5\u987b''\u505a\u597d''\n\n'
     '\u2705 \u9694\u7edd\u7edd\uff1a\u201c'\u201d']
