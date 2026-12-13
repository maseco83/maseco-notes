---
name: pptx-to-doc-converter
description: "ppt转md/docx，用pptx2md转换PPT保留结构。触发：ppt转md、ppt转word、pptx转换。"
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos, linux, windows]
created_at: "2026-09-09"
status: active
tags: [pptx, markdown, docx, conversion, productivity]
---

# PPTX 转换器 Skill

## 概述
将 PowerPoint .pptx 文件转换为结构化 Markdown 或 Word 文档，保留层级结构和表格数据。

## 依赖
- `pptx2md`: `pip install pptx2md`
- `python-docx`: `pip install python-docx`（仅 docx 输出需要）

## 用法
```bash
# Markdown 输出
~/.hermes/hermes-agent/venv/bin/pptx2md input.pptx -o output.md --disable-image --disable-notes

# Word 输出
python3 ~/.hermes/skills/pptx-to-doc-converter/scripts/pptx_to_docx.py input.pptx output.docx
```

## 特性
- 保留幻灯片层级结构
- 完整保留表格数据
- 页码标注 `(1/12)`
- 自动清理 HTML 标签

## 触发词
ppt转md、ppt转word、pptx转换、把 xxx.pptx 转成 md/docx
