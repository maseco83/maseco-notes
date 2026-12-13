#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
task_manager.py — 工作任务管理器
==================================
自然语言驱动的任务创建/更新/查询，双向同步 Obsidian 看板 + REST API。

功能：
  1. 创建任务 — parse 自然语言 → 生成 Obsidian 卡片 + PUT 同步看板 API
  2. 更新任务 — 按 ID 或标题模糊匹配，更新状态/进度/备注
  3. 查询任务 — 按状态/分类筛选列出
  4. 自动分类 — 关键词启发式推断 work/side/study/life/invest
  5. 里程碑管理 — 追加时间节点到 deadline 字段
  6. 变更日志 — 每次操作追加 "## 变更日志" 段落

看板服务器：http://localhost:8766
API：GET /api/tasks, PUT /api/tasks/<id>, GET /api/tasks/<id>
Obsidian 目录：~/maseco-notes/maseco-notes/01_工作/📋_任务卡片/
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

# ─── Paths ───────────────────────────────────────────────────────────────────

BASE_DIR = Path(os.environ.get("TASK_BOARD_DIR", "")) or Path(
    __file__
).resolve().parent
# If this script is copied into the task board dir, use it; otherwise default.
if not BASE_DIR.name == "工作任务台账看板":
    BASE_DIR = Path(
        "/Users/xsx/maseco-notes/maseco-notes/01_工作/工作任务台账看板"
    )

OBSIDIAN_TASK_DIR = Path(
    "/Users/xsx/maseco-notes/maseco-notes/01_工作/📋_任务卡片"
)
KANBAN_URL = os.environ.get(
    "KANBAN_URL", "http://localhost:8766/api/tasks"
)
KANBAN_TASK_URL = lambda tid: f"http://localhost:8766/api/tasks/{tid}"

# ─── Status / Category Mappings ──────────────────────────────────────────────

# User-friendly Chinese → API status key
USER_STATUS_MAP: dict[str, str] = {
    "完成了": "done",
    "已完成": "done",
    "完成": "done",
    "进行中": "progress",
    "在做了": "progress",
    "做中": "progress",
    "待办": "backlog",
    "待开始": "backlog",
    "待规划": "backlog",
    "不做了": "abandoned",
    "终止": "abandoned",
    "已终止": "abandoned",
    "取消": "abandoned",
    "暂停": "paused",
    "暂缓": "paused",
    "挂起": "paused",
}

# Reverse: API status key → Chinese label for Obsidian frontmatter
API_STATUS_LABEL: dict[str, str] = {
    "progress": "进行中",
    "backlog": "待开始",
    "done": "已完成",
    "abandoned": "已终止",
    "paused": "暂停",
}

# Category keywords (label → key)
CATEGORY_KEYWORDS: list[tuple[str, str]] = [
    ("投资", "invest"),
    ("理财", "invest"),
    ("基金", "invest"),
    ("股票", "invest"),
    ("生活", "life"),
    ("家庭", "life"),
    ("购物", "life"),
    ("副业", "side"),
    ("兼职", "side"),
    ("闲鱼", "side"),
    ("电商", "side"),
    ("学习", "study"),
    ("考试", "study"),
    ("培训", "study"),
    ("阅读", "study"),
    ("研究", "study"),
    ("工作", "work"),
    ("会议", "work"),
    ("项目", "work"),
    ("汇报", "work"),
    ("文档", "work"),
    ("审批", "work"),
]

CATEGORY_LABELS: dict[str, str] = {
    "work": "工作/任务",
    "side": "副业/任务",
    "study": "学习/任务",
    "life": "生活/任务",
    "invest": "投资/任务",
}

DEFAULT_CATEGORY_LABEL = "工作/任务"

# ─── Date helpers ────────────────────────────────────────────────────────────

TODAY_STR = datetime.now().strftime("%Y-%m-%d")


def _today() -> str:
    return TODAY_STR


def _parse_deadline(text: str) -> Optional[str]:
    """Try to extract a YYYY-MM-DD date from text. Return None if not found."""
    m = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", text)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return None


def _short_title(title: str, max_len: int = 12) -> str:
    """Truncate title to reasonable length for filename."""
    t = re.sub(r"[\\/:*?\"<>|]", "", title).strip()
    if len(t) <= max_len:
        return t
    return t[:max_len]


# ─── Next task number ───────────────────────────────────────────────────────

def _next_task_number() -> int:
    """Scan existing task files and return next sequential number."""
    nn_vals: list[int] = []
    if OBSIDIAN_TASK_DIR.exists():
        for f in OBSIDIAN_TASK_DIR.glob("task-*.md"):
            m = re.match(r"task-(\d+)", f.stem)
            if m:
                nn_vals.append(int(m.group(1)))
    return max(nn_vals, default=0) + 1


# ─── Natural Language Parser ─────────────────────────────────────────────────

class TaskIntent:
    """Parsed intent from natural language."""

    def __init__(self) -> None:
        self.action: str = "create"  # create, update, query, milestone
        self.title: str = ""
        self.category: str = "work"
        self.status: str = "backlog"
        self.deadline: str = ""
        self.progress: Optional[int] = None
        self.notes: str = ""
        self.milestone: str = ""
        self.tags: list[str] = []
        self.query_status: Optional[str] = None
        self.query_category: Optional[str] = None
        self.match_id: str = ""
        self.match_title: str = ""
        self._status_explicit: bool = False  # track if status was explicitly set


def infer_category(text: str) -> str:
    """Infer category from text using keyword heuristics."""
    lower = text.lower()
    for label, key in CATEGORY_KEYWORDS:
        if label in lower or label in text:
            return key
    return "work"


def parse_natural_language(input_text: str) -> TaskIntent:
    """Parse a natural language command into a TaskIntent.

    Supported patterns:
      - "创建任务 XXX" / "新增 XXX" / "加一个 XXX" → create
      - "更新 task-XX 状态为完成" / "task-01 完成了" → update status
      - "task-01 进度 50" / "task-01 设为 80%" → update progress
      - "查询" / "列出" / "查看" → query
      - "task-01 增加节点 XXX" → milestone
      - "备注 task-01 原因是XXX" → update notes
    """
    intent = TaskIntent()
    text = input_text.strip()

    # ── Detect action ──

    # Query patterns
    if re.search(r"(查询|列出|查看|显示|list|搜索|搜).*任务", text):
        intent.action = "query"
        # Extract filters
        for label, key in CATEGORY_KEYWORDS:
            if label in text:
                intent.query_category = key
                break
        for cn, api_key in USER_STATUS_MAP.items():
            if cn in text:
                intent.query_status = api_key
                break
        return intent

    if re.search(r"^(查询|列出|查看|显示|list|搜索|搜)$", text):
        intent.action = "query"
        return intent

    # Milestone pattern — only when a task ID is present (e.g. "task-01 增加节点：7/25 提交初稿")
    if "task-" in text:
        m = re.search(r"(?:task-\d+)\s*(?:增加|添加|新增|追加|加上)(?:了|)?(?:节点|里程碑|阶段)?[:：]?\s*(.+)", text)
        if m:
            intent.action = "milestone"
            intent.milestone = m.group(1).strip()
            intent.match_id = re.search(r"(task-\d+)", text)
            if intent.match_id:
                intent.match_id = intent.match_id.group(1)
            return intent

    # Update patterns
    # "task-XX 完成了" / "task-XX 状态改为..." / "更新 task-XX ..."
    tid_match = re.search(r"(task-\d+)", text)
    if tid_match:
        intent.match_id = tid_match.group(1)

    # Status update
    for cn, api_key in USER_STATUS_MAP.items():
        if cn in text:
            intent.action = "update"
            intent.status = api_key
            intent._status_explicit = True
            # Extract remaining title/description
            cleaned = re.sub(r"(?:task-\d+)\s*", "", text)
            cleaned = re.sub("|".join(USER_STATUS_MAP.keys()), "", cleaned)
            cleaned = re.sub(r"(?:更新|修改|变更|设为|改为|变成|状态|状态为)\s*", "", cleaned)
            intent.title = cleaned.strip()
            if tid_match and not intent.title:
                intent.title = tid_match.group(1)
            return intent

    # Progress update — check BEFORE status to avoid conflict
    prog_match = re.search(r"(?:进度|progress|百分比|完成率)[:：]?\s*(\d{1,3})\s*%", text)
    if prog_match:
        intent.action = "update"
        intent.progress = int(prog_match.group(1))
        tid = re.search(r"(task-\d+)", text)
        if tid:
            intent.match_id = tid.group(1)
        # Extract remaining text as title
        cleaned = re.sub(r"进度[:：]?\s*\d{1,3}\s*%", "", text)
        cleaned = re.sub(r"progress[:：]?\s*\d{1,3}\s*%", "", cleaned)
        intent.title = cleaned.strip()
        return intent

    # Notes update
    note_match = re.search(r"(?:备注|note|说明|原因)[:：]?\s*(.+)", text)
    if note_match:
        intent.action = "update"
        intent.notes = note_match.group(1).strip()
        tid = re.search(r"(task-\d+)", text)
        if tid:
            intent.match_id = tid.group(1)
        return intent

    # Deadline update
    dl_match = re.search(r"(?:截止|deadline|到期)[:：]?\s*(.+)", text)
    if dl_match:
        intent.action = "update"
        intent.deadline = dl_match.group(1).strip()
        tid = re.search(r"(task-\d+)", text)
        if tid:
            intent.match_id = tid.group(1)
        return intent

    # Default: create task
    # Clean common prefixes
    cleaned = re.sub(r"^(?:创建|新增|加一个|新建|建立|添加|建)\s*", "", text)
    cleaned = re.sub(r"^任务\s*", "", cleaned)

    # Try to extract deadline from text like "明天" / "6/16" / "2026-07-22"
    dl_patterns = [
        r"(?:截止|deadline|到期|于)[:：]?\s*(.+?)(?:\s|$)",
        r"(\d{1,2}/\d{1,2})",
        r"(\d{4}[-/]\d{1,2}[-/]\d{1,2})",
        r"(明天|后天|大后天)",
    ]
    for pat in dl_patterns:
        dm = re.search(pat, cleaned)
        if dm:
            intent.deadline = dm.group(1).strip()
            cleaned = re.sub(pat, "", cleaned, count=1)
            break

    # Try to extract category keyword
    intent.category = infer_category(cleaned)

    intent.title = cleaned.strip()
    intent.action = "create"

    return intent


# ─── Kanban API Client ───────────────────────────────────────────────────────

def kanban_get_all() -> list[dict[str, Any]]:
    """GET /api/tasks — return all tasks."""
    try:
        req = urllib.request.Request(KANBAN_URL)
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read())
    except Exception as e:
        print(f"[WARN] kanban GET failed: {e}", file=sys.stderr)
        return []


def kanban_get_one(task_id: str) -> Optional[dict[str, Any]]:
    """GET /api/tasks/<id>."""
    url = KANBAN_TASK_URL(task_id)
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        print(f"[WARN] kanban GET {task_id} failed: {e}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"[WARN] kanban GET {task_id} failed: {e}", file=sys.stderr)
        return None


def kanban_put(task_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    """PUT /api/tasks/<id> — update or create a task."""
    url = KANBAN_TASK_URL(task_id)
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return json.loads(resp.read())
    except Exception as e:
        print(f"[ERROR] kanban PUT {task_id} failed: {e}", file=sys.stderr)
        raise


def kanban_sync(task_id: str, title: str, category: str, status: str,
                deadline: str, progress: Optional[int], notes: str,
                obsidian_rel: str) -> dict[str, Any]:
    """Sync a task to kanban server with all fields."""
    # Map status to API key
    api_status = status
    if status in API_STATUS_LABEL.values():
        # Reverse lookup
        for k, v in API_STATUS_LABEL.items():
            if v == status:
                api_status = k
                break

    payload: dict[str, Any] = {
        "title": title,
        "category": category,
        "status": api_status,
    }
    if deadline:
        payload["deadline"] = deadline
    if progress is not None:
        payload["progress"] = progress
    if notes:
        payload["notes"] = notes

    # Tags
    cat_label = CATEGORY_LABELS.get(category, DEFAULT_CATEGORY_LABEL)
    payload["tags"] = [cat_label]

    # Obsidian path for mirror
    if obsidian_rel:
        payload["obsidianPath"] = obsidian_rel

    result = kanban_put(task_id, payload)
    return result


# ─── Obsidian File Operations ────────────────────────────────────────────────

def _build_obsidian_path(filename: str) -> Path:
    """Build full path for a task file."""
    return OBSIDIAN_TASK_DIR / filename


def _rel_obsidian_path(filename: str) -> str:
    """Build relative path from vault root for obsidianPath field."""
    full = _build_obsidian_path(filename)
    vault_root = Path("/Users/xsx/maseco-notes/maseco-notes")
    try:
        return str(full.relative_to(vault_root))
    except ValueError:
        return str(full)


def create_obsidian_task(task_id: str, title: str, category: str,
                         status: str, deadline: str, progress: Optional[int],
                         notes: str, log_entry: str) -> Path:
    """Create a new Obsidian task card file."""
    # Determine filename
    nn = task_id.replace("task-", "").replace("_", "")
    short = _short_title(title)
    filename = f"{task_id}_{short}.md"
    filepath = _build_obsidian_path(filename)

    # Status label for display
    status_cn = API_STATUS_LABEL.get(status, status)
    cat_label = CATEGORY_LABELS.get(category, DEFAULT_CATEGORY_LABEL)

    # Emoji for status
    status_emoji = {
        "backlog": "⬜",
        "progress": "🟡",
        "done": "✅",
        "abandoned": "❌",
        "paused": "⏸️",
    }.get(status, "⬜")

    body = f"""---
title: {task_id} {title}
type: 任务卡片
status: {status_cn}
deadline: {deadline or '—'}
created: {_today()}
updated: {_today()}
category: {category}
progress: {progress if progress is not None else 0}
tags:
  - {cat_label}
---

# {title}

## 基本信息
- **编号**：{task_id}
- **任务名**：{title}
- **状态**：{status_emoji} {status_cn}
- **截止/节点**：{deadline or '暂无'}
- **负责人**：你
- **所属月份**：{_today()[:7]}

## 任务描述

（待补充）

## 最新进展

- **{_today()}**：{log_entry}

## 阻塞项 / 风险

- （暂无）

## 关联文件 / 链接

- （待补充）

## 备注
{f'- {notes}' if notes else '- （暂无）'}

## 变更日志
- **{_today()}**：创建任务「{title}」，状态={status_cn}，分类={cat_label}
"""

    filepath.write_text(body, encoding="utf-8")
    return filepath


def append_log_to_task(filepath: Path, log_entry: str) -> None:
    """Append a log entry to the task's ## 变更日志 section."""
    text = filepath.read_text(encoding="utf-8")

    # Check if 变更日志 section exists
    log_section_re = re.compile(
        r"(##\s+变更日志\s*\n)(.*?)(?=\n## |\Z)", re.DOTALL
    )
    m = log_section_re.search(text)

    if m:
        # Insert before the end of the section
        section_end = m.end()
        new_entry = f"- **{_today()}**：{log_entry}\n"
        text = text[:section_end] + new_entry + text[section_end:]
    else:
        # Append new section at the end
        new_section = f"\n## 变更日志\n- **{_today()}**：{log_entry}\n"
        text = text.rstrip() + "\n" + new_section

    filepath.write_text(text, encoding="utf-8")


def update_obsidian_task(filepath: Path, updates: dict[str, Any]) -> None:
    """Update an existing Obsidian task file with new fields."""
    text = filepath.read_text(encoding="utf-8")

    # Parse frontmatter
    fm_re = re.compile(r"^---\s*\n(.*?)\n---\s*", re.DOTALL)
    m = fm_re.search(text)
    if not m:
        return

    fm_text = m.group(1)
    body_start = m.end()
    body = text[body_start:]

    # Update frontmatter
    new_fm_lines: list[str] = []
    for line in fm_text.splitlines():
        updated = False
        for key, val in updates.items():
            pattern = re.compile(
                rf"^({re.escape(key)}\s*:\s*)(.*)$", re.IGNORECASE
            )
            pm = pattern.match(line)
            if pm:
                if key == "tags":
                    cat_label = CATEGORY_LABELS.get(val, DEFAULT_CATEGORY_LABEL)
                    new_fm_lines.append(f"{key}:\n  - {cat_label}")
                elif key == "status":
                    new_fm_lines.append(f"{key}: {API_STATUS_LABEL.get(val, val)}")
                elif key == "progress":
                    new_fm_lines.append(f"{key}: {val}")
                elif key == "deadline":
                    new_fm_lines.append(f"{key}: {val if val else '—'}")
                elif key == "updated":
                    new_fm_lines.append(f"{key}: {_today()}")
                else:
                    new_fm_lines.append(f"{key}: {val}")
                updated = True
                break
        if not updated:
            new_fm_lines.append(line)

    # Ensure updated field exists
    if "updated" not in "".join(new_fm_lines):
        new_fm_lines.append(f"updated: {_today()}")

    new_fm = "\n".join(new_fm_lines)
    new_text = f"---\n{new_fm}\n---\n{body}"

    filepath.write_text(new_text, encoding="utf-8")


# ─── Task Search Helpers ─────────────────────────────────────────────────────

def find_task_by_id_or_title(task_id: str, title: str) -> Optional[dict[str, Any]]:
    """Search kanban API for a task by ID or title fuzzy match."""
    if task_id:
        result = kanban_get_one(task_id)
        if result:
            return result

    if title:
        tasks = kanban_get_all()
        for t in tasks:
            if title.lower() in t.get("title", "").lower() or \
               title in t.get("title", ""):
                return t
    return None


def search_tasks(status: Optional[str] = None,
                 category: Optional[str] = None) -> list[dict[str, Any]]:
    """Query tasks with optional filters."""
    tasks = kanban_get_all()
    results: list[dict[str, Any]] = []
    for t in tasks:
        if status and t.get("status") != status:
            continue
        if category and t.get("category") != category:
            continue
        results.append(t)
    return results


# ─── Main Command Functions ──────────────────────────────────────────────────

def cmd_create(nl_input: str) -> dict[str, Any]:
    """Create a new task from natural language input."""
    intent = parse_natural_language(nl_input)

    if not intent.title:
        return {"success": False, "error": "无法解析任务标题，请提供任务名称。"}

    task_id = f"task-{_next_task_number():02d}"
    log_entry = f"创建任务「{intent.title}」"

    # Create Obsidian file
    filepath = create_obsidian_task(
        task_id=task_id,
        title=intent.title,
        category=intent.category,
        status=intent.status,
        deadline=intent.deadline,
        progress=intent.progress,
        notes=intent.notes,
        log_entry=log_entry,
    )

    # Sync to kanban
    obsidian_rel = _rel_obsidian_path(filepath.name)
    try:
        sync_result = kanban_sync(
            task_id=task_id,
            title=intent.title,
            category=intent.category,
            status=intent.status,
            deadline=intent.deadline,
            progress=intent.progress,
            notes=intent.notes,
            obsidian_rel=obsidian_rel,
        )
    except Exception as e:
        sync_result = {"error": str(e)}

    return {
        "success": True,
        "task_id": task_id,
        "title": intent.title,
        "category": intent.category,
        "status": intent.status,
        "deadline": intent.deadline,
        "progress": intent.progress,
        "file": str(filepath),
        "sync": sync_result,
    }


def cmd_update(nl_input: str) -> dict[str, Any]:
    """Update an existing task."""
    intent = parse_natural_language(nl_input)

    if not intent.match_id and not intent.title:
        return {"success": False, "error": "请提供任务ID（如 task-01）或任务标题。"}

    # Find the task
    task = find_task_by_id_or_title(intent.match_id, intent.title)
    if not task:
        return {"success": False, "error": f"未找到匹配的任务。"}

    task_id = task.get("id", "")
    filepath = None
    obsidian_rel = task.get("obsidianPath", "")

    # Find local file
    if obsidian_rel:
        full_path = Path("/Users/xsx/maseco-notes/maseco-notes") / obsidian_rel
        if full_path.exists():
            filepath = full_path

    updates: dict[str, Any] = {}
    log_parts: list[str] = []

    if intent._status_explicit and intent.status != task.get("status"):
        updates["status"] = intent.status
        log_parts.append(f"状态→{API_STATUS_LABEL.get(intent.status, intent.status)}")

    if intent.progress is not None and intent.progress != task.get("progress"):
        updates["progress"] = intent.progress
        log_parts.append(f"进度→{intent.progress}%")

    if intent.deadline and intent.deadline != task.get("deadline"):
        updates["deadline"] = intent.deadline
        log_parts.append(f"截止→{intent.deadline}")

    if intent.notes:
        updates["notes"] = intent.notes
        log_parts.append(f"备注→{intent.notes}")

    if not updates:
        return {
            "success": True,
            "task_id": task_id,
            "message": "无变更需要更新。",
            "current": task,
        }

    # Update Obsidian file
    if filepath and filepath.exists():
        updates["updated"] = _today()
        update_obsidian_task(filepath, updates)
        append_log_to_task(filepath, "更新：" + "、".join(log_parts))

    # Sync to kanban
    try:
        sync_payload = {k: v for k, v in updates.items() if k != "updated"}
        sync_payload["updated"] = _today()
        sync_result = kanban_put(task_id, sync_payload)
    except Exception as e:
        sync_result = {"error": str(e)}

    return {
        "success": True,
        "task_id": task_id,
        "title": task.get("title", ""),
        "updates": updates,
        "log": log_parts,
        "file": str(filepath) if filepath else None,
        "sync": sync_result,
    }


def cmd_query(nl_input: str) -> dict[str, Any]:
    """Query tasks."""
    intent = parse_natural_language(nl_input)

    if intent.action != "query":
        # Try to parse as update anyway
        return cmd_update(nl_input)

    tasks = search_tasks(
        status=intent.query_status,
        category=intent.query_category,
    )

    # Sort by created desc
    tasks.sort(key=lambda t: t.get("createdAt", ""), reverse=True)

    return {
        "success": True,
        "count": len(tasks),
        "filters": {
            "status": intent.query_status,
            "category": intent.query_category,
        },
        "tasks": tasks,
    }


def cmd_milestone(nl_input: str) -> dict[str, Any]:
    """Add a milestone to an existing task."""
    intent = parse_natural_language(nl_input)

    if not intent.match_id and not intent.title:
        return {"success": False, "error": "请提供任务ID或标题。"}

    task = find_task_by_id_or_title(intent.match_id, intent.title)
    if not task:
        return {"success": False, "error": f"未找到匹配的任务。"}

    task_id = task.get("id", "")
    current_deadline = task.get("deadline", "")

    # Append milestone to deadline
    new_deadline = f"{current_deadline} / {intent.milestone}" if current_deadline else intent.milestone

    updates = {"deadline": new_deadline}
    log_entry = f"增加里程碑节点：{intent.milestone}"

    # Update Obsidian
    obsidian_rel = task.get("obsidianPath", "")
    filepath = None
    if obsidian_rel:
        filepath = Path("/Users/xsx/maseco-notes/maseco-notes") / obsidian_rel

    if filepath and filepath.exists():
        updates["updated"] = _today()
        update_obsidian_task(filepath, updates)
        append_log_to_task(filepath, log_entry)

    # Sync to kanban
    try:
        sync_result = kanban_put(task_id, updates)
    except Exception as e:
        sync_result = {"error": str(e)}

    return {
        "success": True,
        "task_id": task_id,
        "title": task.get("title", ""),
        "milestone": intent.milestone,
        "new_deadline": new_deadline,
        "log": log_entry,
        "file": str(filepath) if filepath else None,
        "sync": sync_result,
    }


# ─── CLI Entry Point ─────────────────────────────────────────────────────────

def print_results(result: dict[str, Any]) -> None:
    """Pretty-print task manager results."""
    if not result.get("success"):
        print(f"❌ 失败：{result.get('error', '未知错误')}", file=sys.stderr)
        return

    print(f"✅ 成功")
    if "task_id" in result:
        print(f"   任务ID：{result['task_id']}")
    if "title" in result:
        print(f"   标题：{result['title']}")
    if "category" in result:
        cat_cn = {
            "work": "工作", "side": "副业", "study": "学习",
            "life": "生活", "invest": "投资",
        }.get(result["category"], result["category"])
        print(f"   分类：{cat_cn}")
    if "status" in result:
        status_cn = API_STATUS_LABEL.get(result["status"], result["status"])
        print(f"   状态：{status_cn}")
    if "deadline" in result and result["deadline"]:
        print(f"   截止：{result['deadline']}")
    if "progress" in result and result["progress"] is not None:
        print(f"   进度：{result['progress']}%")
    if "file" in result and result["file"]:
        print(f"   文件：{result['file']}")
    if "sync" in result:
        sync = result["sync"]
        if sync.get("ok"):
            print(f"   看板同步：✅ OK")
        else:
            print(f"   看板同步：⚠️ {sync.get('error', 'unknown')}")
    if "count" in result:
        print(f"   查询结果：共 {result['count']} 条")
        for t in result.get("tasks", []):
            status_cn = API_STATUS_LABEL.get(t.get("status", ""), t.get("status", ""))
            cat_cn = {
                "work": "工作", "side": "副业", "study": "学习",
                "life": "生活", "invest": "投资",
            }.get(t.get("category", ""), t.get("category", ""))
            print(f"     • {t.get('id', '?')}: {t.get('title', '')[:40]} [{status_cn}] ({cat_cn})")
    if "updates" in result:
        print(f"   变更字段：{', '.join(result['updates'].keys())}")
    if "milestone" in result and result.get("milestone"):
        print(f"   里程碑：{result['milestone']}")
    if "new_deadline" in result and result["new_deadline"]:
        print(f"   新截止：{result['new_deadline']}")
    if result.get("message"):
        print(f"   提示：{result['message']}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="工作任务管理器 — 自然语言驱动的任务 CRUD + Obsidian/看板同步",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
示例用法：
  %(prog)s create "新增任务：准备Q3汇报材料，截止7/30"
  %(prog)s create "创建副业：闲鱼卖充电宝"
  %(prog)s create "学习Python数据分析，下周五前完成"
  %(prog)s update "task-01 完成了"
  %(prog)s update "task-01 进度 80%"
  %(prog)s update "task-01 备注：已联系供应商"
  %(prog)s query "列出所有进行中任务"
  %(prog)s query "查看工作分类任务"
  %(prog)s milestone "task-01 增加节点：7/25 提交初稿"
  %(prog)s demo
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # create
    p_create = subparsers.add_parser("create", help="创建新任务")
    p_create.add_argument("text", help="自然语言描述，如 '新增任务：准备Q3汇报材料'")

    # update
    p_update = subparsers.add_parser("update", help="更新任务")
    p_update.add_argument("text", help="自然语言描述，如 'task-01 完成了'")

    # query
    p_query = subparsers.add_parser("query", help="查询任务")
    p_query.add_argument("text", nargs="?", default="", help="查询条件")

    # milestone
    p_milestone = subparsers.add_parser("milestone", help="添加里程碑")
    p_milestone.add_argument("text", help="如 'task-01 增加节点：7/25 提交初稿'")

    # demo
    subparsers.add_parser("demo", help="演示完整流程")

    args = parser.parse_args()

    if args.command == "create":
        result = cmd_create(args.text)
    elif args.command == "update":
        result = cmd_update(args.text)
    elif args.command == "query":
        result = cmd_query(args.text if args.text else "查询所有任务")
    elif args.command == "milestone":
        result = cmd_milestone(args.text)
    elif args.command == "demo":
        print("=" * 60)
        print("🎬 演示：创建任务 → 同步看板 → 更新状态 → 同步看板")
        print("=" * 60)

        # Step 1: Create
        print("\n📝 步骤1：创建任务")
        r1 = cmd_create("新增任务：测试任务-演示用，分类副业，截止7/30")
        print_results(r1)

        demo_task_id = r1.get("task_id", "")

        # Step 2: Update status
        if demo_task_id:
            print("\n🔄 步骤2：更新状态为进行中")
            r2 = cmd_update(f"{demo_task_id} 进行中")
            print_results(r2)

            # Step 3: Update progress
            print("\n📊 步骤3：更新进度为 30%")
            r3 = cmd_update(f"{demo_task_id} 进度 30%")
            print_results(r3)

            # Step 4: Add milestone
            print("\n🏁 步骤4：添加里程碑")
            r4 = cmd_milestone(f"{demo_task_id} 增加节点：7/25 完成初稿")
            print_results(r4)

            # Step 5: Query
            print("\n🔍 步骤5：查询所有任务")
            r5 = cmd_query("列出所有任务")
            print_results(r5)

            # Cleanup: delete the demo task (both file and kanban)
            print("\n🗑️  清理演示任务...")
            if demo_task_id:
                obsidian_file = r1.get("file", "")
                if obsidian_file and os.path.exists(obsidian_file):
                    os.remove(obsidian_file)
                    print(f"   删除文件：{obsidian_file}")
                # Also remove from kanban cache via DELETE
                try:
                    del_url = f"http://localhost:8766/api/tasks/{demo_task_id}"
                    req = urllib.request.Request(del_url, method="DELETE")
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        data = json.loads(resp.read())
                        print(f"   看板删除：{'OK' if data.get('ok') else 'failed'}")
                except Exception:
                    print(f"   看板删除：跳过（服务器可能不支持 DELETE）")

        print("\n" + "=" * 60)
        print("✅ 演示完成！")
        print("=" * 60)
        return 0
    else:
        parser.print_help()
        return 1

    print_results(result)
    return 0 if result.get("success") else 1


if __name__ == "__main__":
    sys.exit(main())
