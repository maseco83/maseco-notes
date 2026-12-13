---
tags: 
aliases:
---
<%*
const tp = this;
const content = tp.file.content;
const title = tp.file.title;
const vault = app.vault;
const allNotes = vault.getMarkdownFiles();
const noteTitles = allNotes.map(note => note.basename).filter(t => t !== title);

const prompt = `你是 Obsidian 知识管理助手。请根据以下笔记内容和笔记库中已有的笔记标题，完成三件事：
1.  找出 3-5 个最相关的笔记标题，用 [[标题]] 格式列出
2.  生成 3-5 个相关的标签，用 #标签 格式列出
3.  写一句不超过 50 字的摘要

已有的笔记标题：${noteTitles.join(', ')}

当前笔记内容：${content}`;

try {
  const response = await fetch('http://localhost:11434/api/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      model: 'qwen2.5:7b',
      prompt: prompt,
      stream: false
    })
  });

  if (!response.ok) throw new Error('API请求失败');
  
  const data = await response.json();
  const result = data.response;
  tR += `\n---\n\n## 自动关联信息\n${result}`;
} catch (error) {
  tR += `\n---\n\n⚠️ 自动关联信息生成失败：${error.message}`;
}
%>


---

## 自动关联信息（批量生成）
1. [[20260523中药调剂单信息提取（谢丽芳）]], [[20260418东莞市中医院 门诊中药调剂单谢丽芳]], [[用药分析@20260418_171649]]
2. #中药调剂, #用药分析, #东莞中医院
3. 自动生成关联笔记，优化用药信息处理。