---
name: pptx-report-generator
description: "月度汇报 PPT → 结构化文档转换器。触发：ppt转汇报、月度汇报转换。"
tags: [pptx, report, word, docx, markdown, monthly]
category: productivity
created_at: "2026-09-09"
status: active
version: 1.0.0
---

# PPTX 汇报文档生成器 Skill

## 概述
将月度工作汇报 PPT 转换为结构完整、逻辑清晰的 Word 或 Markdown 文档。

## 核心功能
1. **内容提取**：使用 pptx2md 提取 PPT 原始内容
2. **结构重组**：按汇报逻辑组织（概况→问题→计划）
3. **文档生成**：输出标准 Word/Markdown 格式

## 依赖
- `pptx2md`: `pip install pptx2md`
- `python-docx`: `pip install python-docx`

## 使用场景
- 月度汇报材料整理
- PPT 内容转正式文档
- 会议材料归档

## 输出格式
- Markdown：结构化、可编辑
- Word (.docx)：正式汇报文档

## 技术栈
- 前端：pptx2md CLI
- 后端：Python 脚本
- LLM（可选）：MiniMax M3 用于智能重构
