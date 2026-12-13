#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
photo_parser.py — 拍照识别 → 任务解析 → 看板同步
===================================================
Pipeline:
  1. OCR: 从图片中提取文字（tesseract → fallback 纯文本）
  2. Parse: 从文字中解析任务（清单/自然语言/混合）
  3. Match: 模糊匹配现有看板任务
  4. Sync: 更新已有任务 或 创建新任务

与 task_manager.py 的集成：
  - 复用 infer_category()、parse_natural_language() 等工具函数
  - 复用 kanban_get_all()、kanban_put()、cmd_create()
  - 复用 _next_task_number() 生成唯一 ID
  - 复用 create_obsidian_task() + append_log_to_task()

依赖（按需安装）：
  - pytesseract + tesseract-ocr  (推荐，OCR 主力)
  - Pillow                         (图像处理，已安装 12.2.0)
  - 无依赖 fallback: 直接接受纯文本输入

用法：
  # 从图片路径解析并同步
  python3 photo_parser.py /path/to/photo.jpg

  # 从标准输入传入文本
  echo "- [ ] 明天去虎门检查 | 工作 | 7/25" | python3 photo_parser.py -

  # 以 JSON 格式输出结果（不修改看板）
  python3 photo_parser.py /path/to/photo.jpg --dry-run

  # 仅解析，不同步
  python3 photo_parser.py /path/to/photo.jpg --parse-only
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Local imports from the same project — reuse task_manager fully
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from task_manager import (
    infer_category,
    kanban_get_all,
    kanban_put,
    cmd_create,
    _next_task_number,
    create_obsidian_task,
    append_log_to_task,
    _rel_obsidian_path,
    kanban_sync,
    API_STATUS_LABEL,
    CATEGORY_LABELS,
    DEFAULT_CATEGORY_LABEL,
    USER_STATUS_MAP,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

KANBAN_API = "http://localhost:8766"

# Status keywords → Kanban status key
STATUS_KEYWORDS = [
    (["完成", "已做", "✅", "done"], "done"),
    (["进行", "进行中", "🟡", "doing"], "progress"),
    (["暂缓", "暂停", "⏸️", "pause"], "paused"),
    (["终止", "取消", "❌", "abort"], "abandoned"),
    (["待", "计划", "TODO", "todo", "[ ]"], "backlog"),
]

# Date patterns
DATE_PATTERNS = [
    re.compile(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})"),
    re.compile(r"(\d{1,2})[/\.](\d{1,2})(?:\s*(?:年|月|日|$))"),
]

# Checklist line patterns
CHECKLIST_LINE_RE = re.compile(
    r"^[\s]*[-*•]\s*\[([ xX\s✓✔])\]\s*(.+)$"
)
PIPE_DELIMITED_RE = re.compile(
    r"^(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*$"
)
SEMI_COLON_DELIMITED_RE = re.compile(
    r"^(.+?)\s*[;；]\s*(.+?)\s*[;；]\s*(.+?)\s*$"
)
COMMA_DELIMITED_RE = re.compile(
    r"^(.+?)\s*[,，]\s*(.+?)\s*[,，]\s*(.+?)\s*$"
)


# ---------------------------------------------------------------------------
# Phase 1: OCR
# ---------------------------------------------------------------------------

def ocr_from_image(image_path: str) -> str:
    """
    Extract text from an image using pytesseract (if available).
    Falls back to empty string if tesseract is not installed.
    """
    image_path = Path(image_path).expanduser().resolve()
    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    # Try pytesseract first
    try:
        import pytesseract
        from PIL import Image

        img = Image.open(image_path)
        # Chinese Simplified + English
        text = pytesseract.image_to_string(img, lang="chi_sim+eng")
        return text.strip()
    except ImportError:
        pass
    except Exception as exc:
        print(f"[photo_parser] pytesseract error: {exc}", file=sys.stderr)

    # No OCR available — inform user
    print(
        f"[photo_parser] ⚠ tesseract/pytesseract not installed. "
        f"Cannot perform OCR on {image_path}. ",
        file=sys.stderr,
    )
    print(
        "  Install with: brew install tesseract && pip3 install pytesseract",
        file=sys.stderr,
    )
    print(
        "  Or use --text mode to paste text directly.",
        file=sys.stderr,
    )
    return ""


# ---------------------------------------------------------------------------
# Phase 2: Text Parsing
# ---------------------------------------------------------------------------

def resolve_relative_date(text: str) -> Optional[str]:
    """Convert relative date words to actual YYYY-MM-DD."""
    today = datetime.now()
    mapping = {
        "今天": today,
        "明天": today + timedelta(days=1),
        "后天": today + timedelta(days=2),
        "大后天": today + timedelta(days=3),
        "前天": today - timedelta(days=1),
        "大前天": today - timedelta(days=2),
    }
    for word, dt in mapping.items():
        if word in text:
            return dt.strftime("%Y-%m-%d")

    # Weekday mapping
    weekdays_cn = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    weekdays_prefix = ["这", "下", "上"]
    current_weekday = today.weekday()
    for prefix in weekdays_prefix:
        for i, day in enumerate(weekdays_cn):
            word = prefix + day
            if word in text:
                if prefix == "下":
                    days_ahead = (i - current_weekday) % 7 + 7
                elif prefix == "上":
                    days_ahead = (i - current_weekday) % 7 - 7
                else:
                    days_ahead = (i - current_weekday) % 7
                dt = today + timedelta(days=days_ahead)
                return dt.strftime("%Y-%m-%d")

    if "下周" in text:
        days_ahead = (0 - current_weekday) % 7 + 7
        dt = today + timedelta(days=days_ahead)
        return dt.strftime("%Y-%m-%d")
    if "本周" in text:
        days_ahead = 6 - current_weekday
        dt = today + timedelta(days=days_ahead)
        return dt.strftime("%Y-%m-%d")

    return None


def parse_deadline(text: str) -> Optional[str]:
    """Extract a deadline date from text, resolving relative dates."""
    # Try absolute date patterns first
    for pattern in DATE_PATTERNS:
        match = pattern.search(text)
        if match:
            groups = match.groups()
            if len(groups) == 3:
                y, m, d = int(groups[0]), int(groups[1]), int(groups[2])
                return f"{y:04d}-{m:02d}-{d:02d}"
            elif len(groups) == 2:
                m, d = int(groups[0]), int(groups[1])
                y = datetime.now().year
                try:
                    dt = datetime(y, m, d)
                    return dt.strftime("%Y-%m-%d")
                except ValueError:
                    pass

    # Try relative dates
    return resolve_relative_date(text)


def infer_status(text: str) -> str:
    """Infer task status from text markers."""
    lower = text.lower()
    for keywords, status in STATUS_KEYWORDS:
        for kw in keywords:
            if kw.lower() in lower:
                return status
    return "backlog"


def parse_checklist_line(line: str) -> Optional[dict]:
    """
    Parse a single checklist line like:
      - [ ] 去虎门检查 | 工作 | 7/25
      - [x] 完成报告; 工作; 2026-07-20
      - [ ] 买电池，生活，下周
    """
    line = line.strip()
    if not line:
        return None

    # Strip checkbox marker
    cb_match = CHECKLIST_LINE_RE.match(line)
    if cb_match:
        checked = cb_match.group(1).strip().lower() in ("x", "✓", "✔", "completed")
        line = cb_match.group(2).strip()
    else:
        checked = False

    # Try pipe-delimited: task | category | deadline
    m = PIPE_DELIMITED_RE.match(line)
    if m:
        title, cat_raw, dl_raw = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        return {
            "title": title,
            "category": infer_category(cat_raw),
            "deadline": parse_deadline(dl_raw) or parse_deadline(line),
            "status": "done" if checked else infer_status(line),
            "raw": line,
        }

    # Try semicolon-delimited
    m = SEMI_COLON_DELIMITED_RE.match(line)
    if m:
        title, cat_raw, dl_raw = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        return {
            "title": title,
            "category": infer_category(cat_raw),
            "deadline": parse_deadline(dl_raw) or parse_deadline(line),
            "status": "done" if checked else infer_status(line),
            "raw": line,
        }

    # Try comma-delimited
    m = COMMA_DELIMITED_RE.match(line)
    if m:
        title, cat_raw, dl_raw = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        return {
            "title": title,
            "category": infer_category(cat_raw),
            "deadline": parse_deadline(dl_raw) or parse_deadline(line),
            "status": "done" if checked else infer_status(line),
            "raw": line,
        }

    # Fallback: single-line natural language
    deadline = parse_deadline(line)
    return {
        "title": line,
        "category": infer_category(line),
        "deadline": deadline,
        "status": "done" if checked else infer_status(line),
        "raw": line,
    }


def parse_text_blocks(text: str) -> list[dict]:
    """
    Parse OCR-recognized text into structured task dicts.

    Supports:
      - Checklist format: "- [ ] task | cat | deadline"
      - Natural language: "明天去虎门检查"
      - Mixed: list + free-text notes
    """
    tasks = []
    lines = text.splitlines()

    # Detect format type
    checklist_count = sum(1 for l in lines if CHECKLIST_LINE_RE.match(l.strip()))
    total_non_empty = sum(1 for l in lines if l.strip())

    if total_non_empty == 0:
        return tasks

    is_list_format = checklist_count > 0 and checklist_count >= total_non_empty * 0.5

    if is_list_format:
        # Process as checklist
        for line in lines:
            parsed = parse_checklist_line(line)
            if parsed and parsed["title"]:
                tasks.append(parsed)
    else:
        # Natural language / mixed: try to extract tasks from each line
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            # Skip section headers (##, ###)
            if stripped.startswith(("##", "###", "---")):
                continue
            # Skip lines that are clearly not tasks (labels like "状态：", "负责人：")
            if re.match(r"^(状态|负责人|分类|编号|所属|备注|说明|描述)[:：]", stripped):
                continue
            parsed = parse_checklist_line(stripped)
            if parsed and parsed["title"]:
                tasks.append(parsed)

    # Deduplicate by title
    seen_titles = set()
    unique_tasks = []
    for t in tasks:
        key = t["title"].strip().lower()
        if key not in seen_titles:
            seen_titles.add(key)
            unique_tasks.append(t)

    return unique_tasks


# ---------------------------------------------------------------------------
# Phase 3: Keyword Matching
# ---------------------------------------------------------------------------

def find_similar_tasks(title: str, tasks: list[dict], threshold: float = 0.35) -> list[tuple[float, dict]]:
    """
    Return (similarity_score, task) pairs for tasks whose title
    shares significant overlap with *title*.

    Uses a composite score:
      1. difflib.SequenceMatcher ratio on lowercased title
      2. keyword overlap (Chinese character tokens)
    Sorted descending by score.
    """
    title_lower = title.lower()

    def tokenize(text: str) -> set[str]:
        tokens = re.findall(r"\w+", text)
        cn_chars = re.findall(r"[\u4e00-\u9fff]", text)
        return set(tokens) | set(cn_chars)

    title_tokens = tokenize(title_lower)
    results: list[tuple[float, dict]] = []
    for task in tasks:
        t_title = str(task.get("title", "")).lower()
        # SequenceMatcher
        seq_ratio = difflib.SequenceMatcher(None, title_lower, t_title).ratio()
        # Token overlap
        task_tokens = tokenize(t_title)
        if title_tokens and task_tokens:
            union = title_tokens | task_tokens
            overlap = len(title_tokens & task_tokens) / max(len(union), 1)
        else:
            overlap = 0.0
        # Weighted composite
        score = 0.6 * seq_ratio + 0.4 * overlap
        if score >= threshold:
            results.append((score, task))

    results.sort(key=lambda x: x[0], reverse=True)
    return results


def match_tasks(
    parsed_tasks: list[dict],
    existing_tasks: list[dict],
    threshold: float = 0.35,
) -> list[dict]:
    """
    For each parsed task, find matching existing tasks.
    Enriches parsed tasks with 'matches' field.
    """
    for pt in parsed_tasks:
        matches = find_similar_tasks(pt["title"], existing_tasks, threshold=threshold)
        pt["matches"] = [
            {"score": round(score, 3), "task": t}
            for score, t in matches[:3]
        ]
    return parsed_tasks


# ---------------------------------------------------------------------------
# Phase 4: Sync to Kanban
# ---------------------------------------------------------------------------

def sync_tasks(
    parsed_tasks: list[dict],
    existing_tasks: list[dict],
    dry_run: bool = False,
    auto_update: bool = True,
) -> list[dict]:
    """
    Sync parsed tasks to the Kanban:
      - If a strong match exists (score > 0.55), update it via kanban_put
      - Otherwise, create a new task via cmd_create

    Returns list of sync results.
    """
    if dry_run:
        return _dry_run_report(parsed_tasks, existing_tasks)

    results = []

    for pt in parsed_tasks:
        # Find best match
        best_match = None
        best_score = 0.0
        for m in pt.get("matches", []):
            if m["score"] > best_score:
                best_score = m["score"]
                best_match = m["task"]

        if best_match and best_score > 0.55 and auto_update:
            # Update existing task via kanban_put
            updates = {}
            if pt.get("title") and pt["title"] != best_match.get("title", ""):
                updates["title"] = pt["title"]
            if pt.get("category"):
                updates["category"] = pt["category"]
            if pt.get("deadline"):
                updates["deadline"] = pt["deadline"]
            if pt.get("status") and pt["status"] != best_match.get("status", ""):
                updates["status"] = pt["status"]

            if updates:
                # Append a log entry to the obsidian file
                obs_path = best_match.get("obsidianPath", "")
                if obs_path:
                    full_path = Path("/Users/xsx/maseco-notes/maseco-notes") / obs_path
                    if full_path.exists():
                        log_msg = f"照片识别更新: {pt.get('raw', pt.get('title', ''))}"
                        append_log_to_task(full_path, log_msg)

                result = kanban_put(best_match["id"], updates)
                results.append({
                    "action": "updated",
                    "task_id": best_match["id"],
                    "title": best_match.get("title", ""),
                    "updates": updates,
                    "match_score": best_score,
                })
            else:
                results.append({
                    "action": "no_change",
                    "task_id": best_match["id"],
                    "title": best_match.get("title", ""),
                    "reason": "no_fields_changed",
                    "match_score": best_score,
                })
        else:
            # Create new task using existing cmd_create
            # Build a natural-language-style input that cmd_create understands
            nl_input = pt.get("title", "未知任务")
            if pt.get("deadline"):
                nl_input += f" 截止{pt['deadline']}"
            if pt.get("category") and pt["category"] != "work":
                cat_map = {"side": "副业", "study": "学习", "life": "生活", "invest": "投资"}
                nl_input += f" 属于{cat_map.get(pt['category'], pt['category'])}"

            # We use cmd_create which handles the full pipeline
            try:
                create_result = cmd_create(nl_input)
                create_result["_photo_source"] = pt.get("raw", "")
                create_result["_photo_notes"] = (
                    f"来源：拍照识别 ({datetime.now().strftime('%Y-%m-%d %H:%M')})"
                )
                results.append({
                    "action": "created",
                    "task_id": create_result.get("task_id", ""),
                    "title": create_result.get("title", ""),
                    "obsidianPath": create_result.get("file", ""),
                    "_photo_source": pt.get("raw", ""),
                })
            except Exception as exc:
                print(f"[photo_parser] cmd_create failed: {exc}", file=sys.stderr)
                results.append({
                    "action": "create_failed",
                    "title": pt.get("title", ""),
                    "error": str(exc),
                })

    return results


def _dry_run_report(
    parsed_tasks: list[dict],
    existing_tasks: list[dict],
) -> list[dict]:
    """Generate a dry-run report without modifying anything."""
    report = []
    for pt in parsed_tasks:
        matches = find_similar_tasks(pt["title"], existing_tasks, threshold=0.3)
        best = matches[0] if matches else None
        entry = {
            "parsed_title": pt.get("title", ""),
            "category": pt.get("category", "work"),
            "deadline": pt.get("deadline", ""),
            "status": pt.get("status", "backlog"),
            "recommendation": "",
            "match_score": 0.0,
        }
        if best:
            score, task = best
            entry["recommendation"] = "UPDATE" if score > 0.55 else "CREATE_NEW"
            entry["match_score"] = score
            entry["existing_id"] = task.get("id", "")
            entry["existing_title"] = task.get("title", "")
        else:
            entry["recommendation"] = "CREATE_NEW"
        report.append(entry)
    return report


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def parse_photo(
    image_or_text: str,
    dry_run: bool = False,
    parse_only: bool = False,
    auto_update: bool = True,
) -> dict:
    """
    Main entry point: photo → OCR → parse → match → sync.

    Args:
        image_or_text: Path to image file, or "-" for stdin text,
                       or raw text string.
        dry_run: If True, only report what would happen.
        parse_only: If True, only parse and don't sync.
        auto_update: If True, update matching tasks; otherwise only create new.

    Returns:
        dict with 'parsed_tasks', 'matches', 'sync_results', 'ocr_text'
    """
    # Step 1: Get text
    if image_or_text == "-":
        # Read from stdin
        text = sys.stdin.read()
        ocr_source = "stdin"
    elif Path(image_or_text).exists():
        text = ocr_from_image(image_or_text)
        ocr_source = f"image:{image_or_text}"
    else:
        # Treat as raw text
        text = image_or_text
        ocr_source = "raw_text"

    if not text.strip():
        return {
            "error": "No text extracted",
            "ocr_source": ocr_source,
            "parsed_tasks": [],
            "matches": [],
            "sync_results": [],
        }

    # Step 2: Parse tasks
    parsed_tasks = parse_text_blocks(text)

    if parse_only:
        return {
            "ocr_source": ocr_source,
            "ocr_text": text,
            "parsed_tasks": parsed_tasks,
            "matches": [],
            "sync_results": [],
        }

    # Step 3: Fetch existing tasks
    existing_tasks = kanban_get_all()

    # Step 4: Match
    parsed_tasks = match_tasks(parsed_tasks, existing_tasks)

    # Step 5: Sync (or dry-run)
    if not dry_run:
        sync_results = sync_tasks(parsed_tasks, existing_tasks, dry_run=False, auto_update=auto_update)
    else:
        sync_results = _dry_run_report(parsed_tasks, existing_tasks)

    return {
        "ocr_source": ocr_source,
        "ocr_text": text,
        "parsed_tasks": parsed_tasks,
        "matches": [
            {
                "title": pt["title"],
                "matches": [
                    {"score": m["score"], "id": m["task"].get("id"), "title": m["task"].get("title")}
                    for m in pt.get("matches", [])
                ],
            }
            for pt in parsed_tasks
        ],
        "sync_results": sync_results,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="拍照识别 → 任务解析 → 看板同步",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 从图片解析并同步（需要 tesseract）
  python3 photo_parser.py photo.jpg

  # 从标准输入解析文本
  echo "- [ ] 明天去虎门检查 | 工作 | 7/25" | python3 photo_parser.py -

  # 直接传入文本
  python3 photo_parser.py "明天去虎门检查"

  # 仅查看匹配结果，不修改看板
  python3 photo_parser.py photo.jpg --dry-run

  # 仅解析，不匹配不同步
  python3 photo_parser.py photo.jpg --parse-only
        """,
    )
    parser.add_argument(
        "input",
        help="Image path, '-' for stdin, or raw text",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only report what would happen, don't modify tasks",
    )
    parser.add_argument(
        "--parse-only",
        action="store_true",
        help="Only parse text, don't match or sync",
    )
    parser.add_argument(
        "--no-auto-update",
        action="store_true",
        help="Don't update existing tasks, only create new ones",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON",
    )
    args = parser.parse_args()

    result = parse_photo(
        image_or_text=args.input,
        dry_run=args.dry_run,
        parse_only=args.parse_only,
        auto_update=not args.no_auto_update,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        _print_result(result)


def _print_result(result: dict):
    """Pretty-print the result to stdout."""
    if "error" in result:
        print(f"\n❌ {result['error']}", file=sys.stderr)
        return

    print(f"\n{'='*60}")
    print(f"  拍照识别 → 任务解析 → 看板同步")
    print(f"{'='*60}")

    source = result.get("ocr_source", "unknown")
    print(f"\n📷 识别来源: {source}")

    ocr_text = result.get("ocr_text", "")
    if ocr_text:
        print(f"\n📝 OCR 原始文本:")
        for line in ocr_text.splitlines()[:20]:
            print(f"   {line}")
        if len(ocr_text.splitlines()) > 20:
            print(f"   ... ({len(ocr_text.splitlines()) - 20} more lines)")

    parsed = result.get("parsed_tasks", [])
    print(f"\n📋 解析到 {len(parsed)} 个任务:")
    for i, t in enumerate(parsed, 1):
        status_icon = {
            "done": "✅", "progress": "🟡", "backlog": "⚪",
            "paused": "⏸️", "abandoned": "❌"
        }.get(t.get("status", ""), "⚪")
        deadline = t.get("deadline", "")
        cat = t.get("category", "work")
        cat_map = {
            "work": "工作", "side": "副业", "study": "学习",
            "life": "生活", "invest": "投资"
        }
        print(f"   {i}. {status_icon} [{cat_map.get(cat, cat)}] {t['title']}")
        if deadline:
            print(f"      📅 {deadline}")

    matches = result.get("matches", [])
    if matches:
        print(f"\n🔍 匹配结果:")
        for m in matches:
            if m.get("matches"):
                print(f"   📌 '{m['title']}' → 匹配到:")
                for mm in m["matches"][:2]:
                    print(f"      得分 {mm['score']}: {mm.get('title', 'N/A')} (id={mm.get('id', '?')})")
            else:
                print(f"   🆕 '{m['title']}' → 无匹配，将创建新任务")

    sync = result.get("sync_results", [])
    if sync:
        print(f"\n🔄 同步结果:")
        for s in sync:
            action = s.get("action", "?")
            title = s.get("title", "")
            if action == "updated":
                print(f"   ✏️  更新: {title}")
                for k, v in s.get("updates", {}).items():
                    print(f"      {k}: {v}")
            elif action == "created":
                print(f"   ➕ 新建: {title} (id={s.get('task_id', '?')})")
            elif action == "no_change":
                print(f"   ⏭️  无需变更: {title}")
            elif action == "CREATE_NEW":
                print(f"   🆕 建议新建: {title}")
            elif action == "UPDATE":
                print(f"   ✏️  建议更新: {title} (匹配分={s.get('match_score', 0):.2f})")
            elif action == "create_failed":
                print(f"   ❌ 创建失败: {title} — {s.get('error', '')}")

    print(f"\n{'='*60}")


if __name__ == "__main__":
    main()
