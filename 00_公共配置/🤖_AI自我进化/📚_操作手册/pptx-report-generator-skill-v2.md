---
name: pptx-report-generator
description: "PPTX 汇报文档生成器 - 自动提取 PPT 内容并用 LLM 重构为结构化汇报文档。触发：ppt转汇报、月度汇报转换、PPT重构。"
tags: [pptx, report, word, docx, markdown, monthly, llm, 汇报]
category: productivity
created_at: "2026-09-10"
status: active
version: 2.0.0
---

# PPTX 汇报文档生成器 v2

## 概述
将月度工作汇报 PPT 转换为结构完整、逻辑清晰的 Word/Markdown 文档。

## 核心能力
1. **智能提取**：使用 pptx2md 保留表格、数据、层级结构
2. **LLM 重构**：自动调用 LLM 理解内容、重组逻辑、补全衔接
3. **多模型 fallback**：Agnes（免费）→ DeepSeek → Ollama（本地）

## 技术栈
- 前端：pptx2md CLI
- 后端：Python 脚本 + 多 LLM Provider 集成
- 输出：Markdown + Word (.docx)

## 使用方法
```bash
# 基本用法
python3 ~/.hermes/skills/pptx-report-generator/scripts/generate_report.py \
  input.pptx output_dir/

# 仅输出 Markdown
python3 ~/.hermes/skills/pptx-report-generator/scripts/generate_report.py \
  input.pptx output.md --md-only

# 指定模型
python3 ~/.hermes/skills/pptx-report-generator/scripts/generate_report.py \
  input.pptx output_dir/ --model deepseek
```

## 依赖
- `pptx2md`: `pip install pptx2md`
- `python-docx`: `pip install python-docx`
- Agnes API Key（从 config.yaml 自动读取）
- DeepSeek API Key（可选）
- Ollama（可选，本地 fallback）

## 触发词
- ppt转汇报
- 月度汇报转换
- PPT整理成Word
- 把PPT转成结构化文档
