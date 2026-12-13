---
name: doc-to-md-converter
version: 1.0.0
tags: [PDF, Documents, OCR, Word, DOCX, Markdown, Batch]
category: productivity
---

# Doc to MD Converter — 技能说明书

批量将文件夹中的 `.docx`、`.pdf`、`.zip` 文件转换为 `.md`，保持原始目录结构，自动跳过已转换文件。

## When to Use

- 用户说「转 md」「转化资料」「转换文件夹」「把 xxx 转成 md」
- 用户有一批 Word/PDF/压缩包需要从源文件夹批量转成 Markdown
- 用户希望只转换新增/未转化的文件，已转换的跳过
- 输出需要保留原始目录结构，方便后续在 vault 中查找

## 触发词

转md、转化资料、转换文件夹、转成 md、批量转换、转 markdown

## 核心配置

转化记录存在 source 文件夹同级的 `_conversion_index.json`：

```json
{
  "source_path": "/absolute/path/to/source",
  "files": {
    "subdir/file.docx": {
      "md_path": "/absolute/path/to/output/subdir/file.md",
      "converted_at": "2026-08-14T10:30:00",
      "method": "docx"
    }
  }
}
```

## 执行流程

### Step 1 — 收集源文件

```bash
find /path/to/source -type f \( -name "*.docx" -o -name "*.pdf" -o -name "*.zip" \) | sort
```

对每个 `.zip` 文件，先 `unzip -l` 查看内容，只提取 `.docx`/`.pdf` 文件。

### Step 2 — 加载索引，筛选未转化文件

```python
import json, os

index_path = os.path.join(source_path, '_conversion_index.json')
if os.path.exists(index_path):
    with open(index_path) as f:
        index = json.load(f)
else:
    index = {"source_path": source_path, "files": {}}

unconverted = [rel for rel in all_files if rel not in index['files']]
```

若为空，输出已完成报告后结束。

### Step 3 — 按文件类型转换

输出路径保留相对结构：
```
source/subdir/file.docx  →  output/subdir/file.md
source/archive.zip/sub.docx  →  output/archive_sub/file.md
```

#### 3a — .docx 转换

```bash
python /Users/xsx/.hermes/skills/productivity/docx/scripts/docx_read.py <file> --text
```

取 JSON 的 `body` 字段转 Markdown。

#### 3b — 文字版 .pdf

```bash
python /Users/xsx/.hermes/skills/productivity/ocr-and-documents/scripts/extract_pymupdf.py <file> --markdown
```

#### 3c — 扫描版 .pdf（检测方式）

先用 3b 跑一次，若输出为空则改用：

```bash
python /Users/xsx/.hermes/skills/productivity/ocr-and-documents/scripts/extract_marker.py <file>
```

#### 3d — .zip 文件

1. `unzip -o archive.zip -d /tmp/zip_<hash>`
2. 遍历解压出的 .docx/.pdf，按 3a/3b/3c 处理
3. 输出路径：保留 zip 内相对路径（去掉 zip 文件名一层）
4. 清理临时目录

### Step 4 — 写索引

每次成功转换后追加到 `_conversion_index.json`。

### Step 5 — 输出报告

```
✅ 已转换 3 个文件
  - work/report.docx      → vault/工作/report.md      (docx)
  - work/diagram.pdf      → vault/工作/diagram.md     (pymupdf)
  - ref/guide.zip         → vault/参考/guide.md       (zip, 含2个docx)

⏭️ 跳过 2 个（已转化）
  - work/old_report.docx
  - ref/notes.pdf

📁 源文件夹：/path/to/source
📁 输出位置：~/maseco-notes/maseco-notes/<target_dir>
```

## 调用规范

派单时 context 须含：

- `source_path`：源文件夹绝对路径
- `output_base`：输出到 vault 的根目录（如 `01_工作/`）

## 注意事项

- `.doc`（旧格式）不支持，提示用户先转 `.docx`
- 大 zip（>100MB）提醒确认再解压
- marker-pdf 需 ~3-5GB，首次使用前检查磁盘空间
- 索引损坏（JSON parse error）→ 清空重建，不报错
- 转换中途失败不影响其他文件（每个文件独立 try/except）

## 相关文件

- Skill 主文件：`/Users/xsx/.hermes/skills/doc-to-md-converter/SKILL.md`
- 依赖 skill：`docx`、`ocr-and-documents`、`pdf`
