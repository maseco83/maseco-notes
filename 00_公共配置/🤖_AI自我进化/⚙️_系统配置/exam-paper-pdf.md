---
title: "exam-paper-pdf — 中文试卷 PDF 生成"
created: 2026-06-30
updated: 2026-06-30
source: Hermes Skill
---

# exam-paper-pdf — 中文试卷 PDF 生成

> 用途：将中文试卷内容（数学/语文等）排版为可打印 PDF，支持多套卷子、答案汇总、答题空间。

## 技术栈

- **fpdf2** — PDF 生成（轻量、可控）
- **pypdf** — 多 PDF 合并
- **fontTools** — .ttc 字体提取为 .ttf（macOS 系统字体兼容）

```bash
pip install fpdf2 pypdf fonttools
```

## macOS 系统字体

| 用途 | 字体 | 路径 |
|---|---|---|
| 标题/粗体 | 黑体 | `/System/Library/Fonts/STHeiti Medium.ttc` |
| 阅读材料/正文 | 宋体 | `/System/Library/Fonts/Supplemental/Songti.ttc` |

### 注册字体

```python
from fpdf import FPDF

class ExamPDF(FPDF):
    def __init__(self):
        super().__init__(format="A4")
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(22, 20, 22)
        self.add_font("hei", "", "/System/Library/Fonts/STHeiti Medium.ttc")
        self.add_font("song", "", "/System/Library/Fonts/Supplemental/Songti.ttc")
        self.add_font("hei", "B", "/System/Library/Fonts/STHeiti Medium.ttc")
```

### 字体大小规范

| 元素 | 字体 | 字号 |
|---|---|---|
| 试卷大标题 | hei B | 15-16pt |
| 大题标题（一、二...） | hei B | 12-13pt |
| 小题标题（1. 2. ...） | hei B | 11.5pt |
| 正文/题目 | hei | 10-11pt |
| 阅读材料/文言文 | song | 10.5pt |
| 答案页 | song | 10.5pt |

## 页面布局

- A4 纸张
- 页边距：左右 22mm，上下 20mm
- 自动分页边距：底部 18mm
- 标题分隔线：rgb(150,150,150)，粗细 0.5

## 数据结构

每套卷子拆为独立 `data_pN.py`：

```python
PN = {
    "title": "试卷标题",
    "part1": {"title": "...", "items": [...]},
    "reading": {
        "inner": {"title": "...", "passage": "...", "questions": [...]},
        "outer": {"title": "...", "passage": "...", "questions": [...]},
    },
    "kouyu": {"title": "...", "text": "..."},
    "zuowen": {"title": "...", "text": "...", "req": "..."},
    "ans": {
        "part1": [...],
        "reading": [...],
        "kouyu": "...",
        "zuowen": "...",
    },
}
```

## 渲染流程

```
封面 → 试卷一 → 试卷二 → 试卷三 → 试卷四 → 答案汇总
```

### 答案页规范

⚠️ **答案统一放最后，不跟在每套卷子后面！**

每套答案独占一页，按题型分区：一、二、三、四。

## 答题空间设计

### 数学试卷
| 题型 | 空间 |
|---|---|
| 简算/解方程 | 每题下方 20-22mm 空白 + 灰色引导线 |
| 操作题 | 45mm 带网格线的绘图区 |
| 应用题 | 每题下方 35-38mm 空白 + 横线 |

### 语文试卷
| 题型 | 空间 |
|---|---|
| 句子练习/仿写 | 每题下方 8mm 下划线 |
| 阅读理解问答 | 每题下方 8-10mm |
| 习作 | 15 行书写线（每行 10mm，约 450 字） |
| 口语交际 | 3 行空白 |

引导线颜色：rgb(180,180,180)，间距 8mm。

## 常见坑点

| 问题 | 原因 | 解决 |
|---|---|---|
| 中文显示黑格子 | 未注册中文字体 | `add_font()` 注册 |
| "Not enough horizontal space" | .ttc 字体 metric 解析失败 | 提取为 .ttf |
| PDF 体积过小 | 字体未嵌入 | 检查 `add_font()` |
| 答案混在试卷中 | 设计时未分离 | 单独 `render_all_answers()` |
| 阅读材料与题目混淆 | 未用不同字体区分 | 阅读材料用 song 字体 |

### .ttc 字体提取

```python
from fontTools.ttLib import TTCollection
c = TTCollection("/System/Library/Fonts/STHeiti Medium.ttc")
c.fonts[0].save("/tmp/STHeiti-Medium.ttf")
```

## 合并 PDF

```python
from pypdf import PdfWriter
writer = PdfWriter()
for path in [cover, p1, p2, p3, p4, answers]:
    writer.append(path)
with open(output, "wb") as f:
    writer.write(f)
```

## 经验汇总（数学 + 语文）

### 共同流程
```
用户给内容 → 拆数据文件(data_p1~4.py) → 写生成脚本 → pip install → 运行 → Preview验证
```

### 共同要点
- 每套卷子独立生成 PDF，最后用 pypdf 合并
- 答案汇总页每套独占一页，集中放最后
- 封面统一格式：标题 + 四套名称 + 姓名班级成绩栏
- 页边距：左右 22mm，上下 20mm，自动分页边距 18mm

### 数学特点
- 四、五、六题需留答题空间（简算/操作/应用题各有不同规格）
- 答案含详细计算过程和解析

### 语文特点
- 阅读理解 passages 用 song 字体区分
- 习作预留 15 行书写线
- 口语交际预留 3 行空白
- 答案相对简洁，含必要解析
