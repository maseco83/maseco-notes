#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
工作任务台账看板 - REST API server with bidirectional sync
=========================================================
- Static file serving for the kanban dashboard (index.html).
- REST API: GET /api/tasks, PUT /api/tasks/<id>, GET /api/tasks/<id>.
- Parses Obsidian Markdown files under ``OBSIDIAN_TASK_DIR``
  (one file per task with YAML frontmatter).
- Writes changes back to tasks_data.json (cache) and, where a
  matching obsidianPath exists, mirrors status / deadline /
  category / progress changes back to the Obsidian MD frontmatter.
- Uses ``watchdog`` to listen for changes in the Obsidian task
  folder and refresh the in-memory cache so the dashboard shows
  edits made directly inside Obsidian.
- Falls back to polling every ``POLL_INTERVAL`` seconds so the
  server keeps working even on filesystems where watchdog is
  unreliable (network drives, external volumes).

Usage:
    python3 server.py            # default :8766
    python3 server.py 8800       # custom port
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
import traceback
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import mimetypes
from typing import Any
from urllib.parse import urlparse, unquote

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
CACHE_FILE = BASE_DIR / "tasks_data.json"
STATIC_DIR = BASE_DIR

# The Obsidian task folder (relative to maseco-notes vault root).
# Each task lives in its own .md file with YAML frontmatter.
OBSIDIAN_TASK_DIR = (BASE_DIR.parent / "📋_任务卡片").resolve()
OBSIDIAN_VAULT_ROOT = BASE_DIR.parent.resolve()  # maseco-notes/

# Status mapping: Obsidian frontmatter -> dashboard status string.
STATUS_MAP_FRONT = {
    "进行中": "progress",
    "待开始": "backlog",
    "待规划": "backlog",
    "已完成": "done",
    "完成": "done",
    "暂缓": "paused",
    "终止": "abandoned",
    "已终止": "abandoned",
    "取消": "abandoned",
}
STATUS_MAP_BACK = {
    "progress": "进行中",
    "backlog": "待开始",
    "done": "已完成",
    "paused": "暂停",
    "abandoned": "已终止",
}

# Category -> Obsidian tags[0] mapping (Chinese tag label).
CATEGORY_LABELS = {
    "work": "工作/任务",
    "side": "副业/任务",
    "study": "学习/任务",
    "life": "生活/任务",
    "invest": "投资/任务",
}
CATEGORY_LABEL_TO_KEY = {v: k for k, v in CATEGORY_LABELS.items()}
DEFAULT_CATEGORY_LABEL = "工作/任务"

# How often to re-scan the folder as a safety net (seconds).
POLL_INTERVAL = 5.0

DEFAULT_PORT = 8766

# ---------------------------------------------------------------------------
# YAML frontmatter helpers (no PyYAML dependency)
# ---------------------------------------------------------------------------

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)


def _coerce_value(raw: str) -> Any:
    """Best-effort YAML scalar coercion (str/int/float/bool/empty)."""
    s = raw.strip()
    if not s:
        return ""
    if s.startswith('"') and s.endswith('"'):
        return s[1:-1]
    if s.startswith("'") and s.endswith("'"):
        return s[1:-1]
    low = s.lower()
    if low in ("true", "yes"):
        return True
    if low in ("false", "no"):
        return False
    if low in ("null", "~"):
        return None
    # dates
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return s
    if re.fullmatch(r"\d{4}-\d{2}", s):
        return s
    # numbers
    if re.fullmatch(r"-?\d+", s):
        try:
            return int(s)
        except ValueError:
            return s
    if re.fullmatch(r"-?\d+\.\d+", s):
        try:
            return float(s)
        except ValueError:
            return s
    return s


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Return (frontmatter_dict, body_str). Empty dict if no frontmatter."""
    m = FRONTMATTER_RE.match(text)
    if not m:
        return {}, text
    fm_raw, body = m.group(1), m.group(2)
    fm: dict[str, Any] = {}
    current_list_key: str | None = None
    current_dict_key: str | None = None
    current_dict_item: dict[str, str] | None = None
    for raw_line in fm_raw.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            current_list_key = None
            current_dict_key = None
            current_dict_item = None
            continue
        # List item:  - value  or  - key: value
        list_match = re.match(r"^\s*-\s+(.*)$", line)
        if list_match and current_list_key:
            item_text = list_match.group(1).strip()
            # - key: value inside a list of mappings
            kv = re.match(r"^([\w\u4e00-\u9fff_-]+)\s*:\s*(.*)$", item_text)
            if kv and ":" in item_text and current_dict_item is not None:
                current_dict_item[kv.group(1).strip()] = _coerce_value(kv.group(2))
                continue
            if item_text:
                fm[current_list_key].append(_coerce_value(item_text))
            continue
        # Inline key: value
        kv = re.match(r"^([\w\u4e00-\u9fff_-]+)\s*:\s*(.*)$", line)
        if kv:
            key, val = kv.group(1).strip(), kv.group(2).strip()
            current_dict_item = None
            if val == "":
                # Could be start of a list of scalars OR a list of mappings.
                # Heuristic: peek next non-empty line.
                fm[key] = []
                current_list_key = key
                current_dict_key = key
                current_dict_item = None
                continue
            if val.startswith("[") and val.endswith("]"):
                # inline list
                inner = val[1:-1].strip()
                if not inner:
                    fm[key] = []
                else:
                    fm[key] = [_coerce_value(p.strip()) for p in inner.split(",")]
                current_list_key = None
                current_dict_key = None
                continue
            # Mapping start (rare in our files but tolerate)
            fm[key] = _coerce_value(val)
            current_list_key = None
            current_dict_key = None
    return fm, body


def write_frontmatter(file_path: Path, fm: dict[str, Any], body: str) -> None:
    """Re-serialize ``fm`` and ``body`` back into the Markdown file."""
    lines: list[str] = ["---"]
    for key, val in fm.items():
        if isinstance(val, list):
            if not val:
                lines.append(f"{key}: []")
            else:
                lines.append(f"{key}:")
                for item in val:
                    if isinstance(item, dict):
                        first = True
                        for k, v in item.items():
                            prefix = f"{k}:" if first else f"  {k}:"
                            lines.append(f"  - {prefix} {v}")
                            first = False
                        # ensure the single-item dict still renders correctly
                    else:
                        lines.append(f"  - {item}")
        else:
            lines.append(f"{key}: {val}")
    lines.append("---")
    lines.append("")
    if body:
        lines.append(body if body.endswith("\n") else body + "\n")
    file_path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Task parsing
# ---------------------------------------------------------------------------

CATEGORY_HEURISTIC = [
    ("投资", "invest"),
    ("生活", "life"),
    ("副业", "side"),
    ("学习", "study"),
    ("研究", "study"),
    ("工作", "work"),
]


def _infer_category(fm: dict[str, Any], body: str, tags: list[str]) -> str:
    for t in tags:
        for label, key in CATEGORY_HEURISTIC:
            if label in str(t):
                return key
    blob = " ".join(
        [str(fm.get("title", "")), str(fm.get("category", "")), body[:200]]
    )
    for label, key in CATEGORY_HEURISTIC:
        if label in blob:
            return key
    return "work"


def _normalize_status(fm: dict[str, Any]) -> str:
    raw = str(fm.get("status", "")).strip()
    if not raw:
        return "backlog"
    # Direct mapping table.
    for k, v in STATUS_MAP_FRONT.items():
        if k in raw:
            return v
    # Fallback heuristic.
    if "完成" in raw or "✅" in raw:
        return "done"
    if "终止" in raw or "取消" in raw:
        return "abandoned"
    if "暂缓" in raw or "暂停" in raw or "挂起" in raw:
        return "paused"
    if "进行" in raw or "🟡" in raw:
        return "progress"
    return "backlog"


def _extract_milestones(body: str) -> list[dict[str, str]]:
    """Pull a simple list of {name, date} from a '## 里程碑' or
    '## 时间节点' section if present, otherwise look for bullet
    items that read like milestone dates."""
    milestones: list[dict[str, str]] = []
    in_section = False
    section_re = re.compile(r"^##\s+(里程碑|时间节点|节点|计划|截止)")
    bullet_re = re.compile(r"^[\s\-*]+\s*(.+)")
    date_re = re.compile(r"(\d{1,2}[/\.月]\d{1,2}|\d{4}-\d{2}-\d{2})")
    for line in body.splitlines():
        if section_re.match(line):
            in_section = True
            continue
        if in_section and line.startswith("## "):
            in_section = False
        if not in_section:
            continue
        m = bullet_re.match(line)
        if not m:
            continue
        text = m.group(1).strip()
        # Strip markdown emphasis & leading icons.
        text = re.sub(r"^\*\*|\*\*$", "", text).strip()
        date_match = date_re.search(text)
        if date_match:
            milestones.append({"name": text, "date": date_match.group(1)})
            if len(milestones) >= 6:
                break
    return milestones


def _extract_progress(body: str, fm: dict[str, Any]) -> int:
    raw = fm.get("progress")
    if raw is None or raw == "":
        # Heuristic: look for explicit percent strings in body.
        m = re.search(r"进度\s*[:：]?\s*(\d{1,3})\s*%", body)
        if m:
            return max(0, min(100, int(m.group(1))))
        return 0
    try:
        return max(0, min(100, int(float(str(raw)))))
    except (ValueError, TypeError):
        return 0


def _extract_logs(body: str, fm: dict[str, Any]) -> list[dict[str, str]]:
    """Pull latest progress entries from a '## 最新进展' / '## 变更日志' section."""
    logs: list[dict[str, str]] = []
    section_re = re.compile(r"^##\s+(最新进展|变更日志|进展|进度|更新)")
    in_section = False
    date_re = re.compile(r"(\d{4}-\d{2}-\d{2}|\d{1,2}[/\.]\d{1,2})")
    for line in body.splitlines():
        if section_re.match(line):
            in_section = True
            continue
        if in_section and line.startswith("## "):
            in_section = False
        if not in_section:
            continue
        line = line.strip()
        if not line or line in ("---",):
            continue
        if line.startswith("- "):
            text = line[2:].strip()
            text = re.sub(r"^\*\*|\*\*$", "", text)
            dm = date_re.search(text)
            date = dm.group(1) if dm else ""
            content = text
            if date and date in content:
                content = content.replace(date, "", 1).strip(" ：:—-")
            logs.append({"date": date, "content": content})
    return logs[:8]  # cap to keep payload small


def parse_task_file(md_path: Path) -> dict[str, Any] | None:
    """Parse one Obsidian task MD file into our task dict."""
    try:
        text = md_path.read_text(encoding="utf-8")
    except OSError:
        return None
    fm, body = parse_frontmatter(text)
    if not fm and not body.strip():
        return None
    title = str(fm.get("title", "") or md_path.stem).strip()
    if not title:
        title = md_path.stem
    tags_raw = fm.get("tags", [])
    if isinstance(tags_raw, str):
        tags = [tags_raw]
    elif isinstance(tags_raw, list):
        tags = [str(t) for t in tags_raw]
    else:
        tags = []
    category = _infer_category(fm, body, tags)
    status = _normalize_status(fm)
    deadline_raw = fm.get("deadline")
    deadline = None
    if deadline_raw:
        m = re.search(r"(\d{4}-\d{2}-\d{2})", str(deadline_raw))
        if m:
            deadline = m.group(1)
    created = str(fm.get("created", "") or "")[:10] or None
    updated = str(fm.get("updated", "") or "")[:10] or None
    obsidian_rel = str(md_path.relative_to(OBSIDIAN_VAULT_ROOT))
    task_id = (
        re.sub(r"[^A-Za-z0-9\u4e00-\u9fff_-]+", "-", md_path.stem)
        or f"task-{int(time.time())}"
    )
    return {
        "id": task_id,
        "title": title,
        "category": category,
        "status": status,
        "priority": str(fm.get("priority", "medium") or "medium"),
        "deadline": deadline,
        "created": created,
        "updated": updated,
        "summary": body.strip()[:1200],
        "tags": tags,
        "obsidianPath": obsidian_rel,
        "milestones": _extract_milestones(body),
        "logs": _extract_logs(body, fm),
        "progress": _extract_progress(body, fm),
        "notes": str(fm.get("notes", "") or ""),
        "createdAt": datetime.fromtimestamp(md_path.stat().st_ctime).isoformat(),
        "updatedAt": datetime.fromtimestamp(md_path.stat().st_mtime).isoformat(),
    }


def scan_obsidian_tasks() -> list[dict[str, Any]]:
    """Read every .md file in OBSIDIAN_TASK_DIR and return parsed tasks."""
    if not OBSIDIAN_TASK_DIR.exists():
        return []
    tasks: list[dict[str, Any]] = []
    for md in sorted(OBSIDIAN_TASK_DIR.glob("task-*.md")):
        parsed = parse_task_file(md)
        if parsed is not None:
            tasks.append(parsed)
    return tasks


# ---------------------------------------------------------------------------
# Cache + watcher
# ---------------------------------------------------------------------------

class TaskCache:
    """Thread-safe in-memory cache that reloads on demand."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._tasks: list[dict[str, Any]] = []
        self._loaded_at: float = 0.0

    def get(self, force: bool = False) -> list[dict[str, Any]]:
        with self._lock:
            if force or not self._tasks or (time.time() - self._loaded_at) > 60:
                self._tasks = scan_obsidian_tasks()
                self._loaded_at = time.time()
            return list(self._tasks)

    def upsert(self, task: dict[str, Any]) -> None:
        with self._lock:
            for i, existing in enumerate(self._tasks):
                if existing.get("id") == task.get("id"):
                    self._tasks[i] = task
                    break
            else:
                self._tasks.append(task)
            self._persist()

    def bulk_replace(self, tasks: list[dict[str, Any]]) -> None:
        with self._lock:
            self._tasks = list(tasks)
            self._persist()

    def _persist(self) -> None:
        try:
            CACHE_FILE.write_text(
                json.dumps(self._tasks, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as exc:
            print(f"[server] failed to persist cache: {exc}", file=sys.stderr)


CACHE = TaskCache()


def _try_enable_watchdog() -> threading.Thread | None:
    try:
        from watchdog.events import FileSystemEventHandler
        from watchdog.observers import Observer
    except ImportError:
        print(
            "[server] watchdog not available - falling back to polling every "
            f"{POLL_INTERVAL:.0f}s",
            file=sys.stderr,
        )
        return None

    class Handler(FileSystemEventHandler):
        def on_any_event(self, event):  # noqa: D401
            # Invalidate cache so next GET picks up changes.
            with CACHE._lock:
                CACHE._loaded_at = 0

    if not OBSIDIAN_TASK_DIR.exists():
        print(
            f"[server] obsidian task dir missing: {OBSIDIAN_TASK_DIR}",
            file=sys.stderr,
        )
    observer = Observer()
    observer.schedule(Handler(), str(OBSIDIAN_TASK_DIR), recursive=False)
    observer.daemon = True
    observer.start()
    print(
        f"[server] watchdog monitoring {OBSIDIAN_TASK_DIR}",
        file=sys.stderr,
    )

    def keep_alive():
        while True:
            time.sleep(POLL_INTERVAL * 2)
            try:
                if not observer.is_alive():
                    break
            except Exception:
                break

    t = threading.Thread(target=keep_alive, daemon=True)
    t.start()
    return t


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------

class KanbanHandler(BaseHTTPRequestHandler):
    server_version = "KanbanServer/1.0"

    # ---- helpers ------------------------------------------------------
    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, fs_path: Path) -> None:
        if not fs_path.exists() or not fs_path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return
        try:
            data = fs_path.read_bytes()
        except OSError:
            self.send_error(HTTPStatus.INTERNAL_SERVER_ERROR, "Read error")
            return
        ctype, _ = mimetypes.guess_type(str(fs_path))
        if ctype is None:
            ctype = "application/octet-stream"
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: D401
        sys.stderr.write(
            f"[{datetime.now().strftime('%H:%M:%S')}] {fmt % args}\n"
        )

    # ---- routing ------------------------------------------------------
    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header(
            "Access-Control-Allow-Methods", "GET, POST, PUT, OPTIONS"
        )
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        path = unquote(url.path).rstrip("/") or "/"
        if path == "/" or path == "/index.html":
            self._send_static(STATIC_DIR / "index.html")
            return
        if path == "/tasks_data.json":
            self._send_static(CACHE_FILE)
            return
        if path == "/api/tasks":
            tasks = CACHE.get()
            self._send_json(HTTPStatus.OK, tasks)
            return
        if path.startswith("/api/tasks/"):
            task_id = path[len("/api/tasks/"):]
            task = next(
                (t for t in CACHE.get() if t.get("id") == task_id), None
            )
            if task is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
            else:
                self._send_json(HTTPStatus.OK, task)
            return
        if path == "/api/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "tasks": len(CACHE.get()),
                    "watchdog": HAS_WATCHDOG,
                    "obsidian": str(OBSIDIAN_TASK_DIR),
                },
            )
            return
        # Fallback: serve static asset
        candidate = (STATIC_DIR / path.lstrip("/")).resolve()
        try:
            candidate.relative_to(STATIC_DIR)
        except ValueError:
            self.send_error(HTTPStatus.FORBIDDEN, "Forbidden")
            return
        self._send_static(candidate)

    def do_POST(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        path = unquote(url.path).rstrip("/")
        if path != "/api/tasks":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "no_such_endpoint"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "bad_json", "detail": str(exc)})
            return
        if not isinstance(payload, dict):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "expected_object"})
            return

        # Generate a unique ID if not provided
        task_id = payload.get("id", "new-task-" + str(int(time.time())))
        payload["id"] = task_id

        # Set obsidianPath if not provided (so it gets mirrored to Obsidian)
        if "obsidianPath" not in payload:
            payload["obsidianPath"] = f"📋_任务卡片/{task_id}.md"

        tasks = CACHE.get(force=True)
        tasks.append(payload)
        CACHE.bulk_replace(tasks)

        # Mirror to Obsidian
        updated_task = _apply_update(payload, payload)
        if updated_task.get("obsidianPath"):
            mirror_status = _mirror_to_obsidian(updated_task)
        else:
            mirror_status = "skipped"
        self._send_json(HTTPStatus.CREATED, {
            "ok": True,
            "task": updated_task,
            "mirror": mirror_status,
        })

    def do_PUT(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        path = unquote(url.path).rstrip("/")
        if not path.startswith("/api/tasks/"):
            self._send_json(
                HTTPStatus.NOT_FOUND, {"error": "no_such_endpoint"}
            )
            return
        task_id = path[len("/api/tasks/"):]
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(
                HTTPStatus.BAD_REQUEST, {"error": "bad_json", "detail": str(exc)}
            )
            return
        if not isinstance(payload, dict):
            self._send_json(
                HTTPStatus.BAD_REQUEST, {"error": "expected_object"}
            )
            return

        tasks = CACHE.get(force=True)
        target = next((t for t in tasks if t.get("id") == task_id), None)
        if target is None:
            target = {"id": task_id}
            tasks.append(target)

        updated_task = _apply_update(target, payload)
        CACHE.bulk_replace(tasks)
        # Try to mirror to Obsidian file if obsidianPath given.
        if updated_task.get("obsidianPath"):
            mirror_status = _mirror_to_obsidian(updated_task)
        else:
            mirror_status = "skipped"
        self._send_json(
            HTTPStatus.OK,
            {
                "ok": True,
                "task": updated_task,
                "mirror": mirror_status,
            },
        )

    def do_DELETE(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        path = unquote(url.path).rstrip("/")
        if not path.startswith("/api/tasks/"):
            self._send_json(
                HTTPStatus.NOT_FOUND, {"error": "no_such_endpoint"}
            )
            return
        task_id = path[len("/api/tasks/"):]
        tasks = CACHE.get(force=True)
        before = len(tasks)
        tasks = [t for t in tasks if t.get("id") != task_id]
        if len(tasks) == before:
            self._send_json(
                HTTPStatus.NOT_FOUND, {"error": "task_not_found"}
            )
            return
        CACHE.bulk_replace(tasks)
        self._send_json(
            HTTPStatus.OK,
            {"ok": True, "deleted": task_id, "remaining": len(tasks)},
        )


# ---------------------------------------------------------------------------
# PUT-side helpers
# ---------------------------------------------------------------------------

def _apply_update(task: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "title",
        "category",
        "status",
        "priority",
        "deadline",
        "created",
        "updated",
        "summary",
        "tags",
        "progress",
        "notes",
        "milestones",
        "logs",
        "obsidianPath",
    }
    for key in allowed:
        if key in patch:
            task[key] = patch[key]
    task["updatedAt"] = datetime.now().isoformat()
    if not task.get("createdAt"):
        task["createdAt"] = task["updatedAt"]
    return task


def _mirror_to_obsidian(task: dict[str, Any]) -> str:
    rel = task.get("obsidianPath", "")
    if not rel:
        return "skipped"
    target = (OBSIDIAN_VAULT_ROOT / rel).resolve()
    try:
        target.relative_to(OBSIDIAN_VAULT_ROOT)
    except ValueError:
        return "outside_vault"

    # If file doesn't exist, create it with initial content
    if not target.exists():
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            fm = {
                "title": task.get("title", target.stem),
                "status": STATUS_MAP_BACK.get(task.get("status", ""), "进行中"),
                "category": task.get("category", "work"),
                "priority": task.get("priority", "medium"),
                "created": task.get("created", datetime.now().strftime("%Y-%m-%d")),
                "updated": datetime.now().strftime("%Y-%m-%d"),
                "tags": [CATEGORY_LABELS.get(task.get("category", ""), DEFAULT_CATEGORY_LABEL)],
            }
            if task.get("deadline"):
                fm["deadline"] = task["deadline"]
            if task.get("progress") is not None:
                fm["progress"] = int(task["progress"])
            # Build initial body
            body_lines = [f"# {task.get('title', target.stem)}", ""]
            ms = task.get("milestones") or []
            if ms:
                body_lines.append("## 里程碑"); body_lines.append("")
                for m in ms:
                    body_lines.append(f"- {m.get('date','')} {m.get('name','')}".strip())
                body_lines.append("")
            logs = task.get("logs") or []
            if logs:
                body_lines.append("## 变更日志"); body_lines.append("")
                for l in logs:
                    body_lines.append(f"- **{l.get('date','')}**: {l.get('content','')}")
                body_lines.append("")
            write_frontmatter(target, fm, "\n".join(body_lines))
            return "created"
        except OSError as exc:
            print(f"[server] create failed: {exc}", file=sys.stderr)
            return "write_error"

    try:
        text = target.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
    except OSError:
        return "read_error"
    fm["title"] = task.get("title", fm.get("title", target.stem))
    new_status_label = STATUS_MAP_BACK.get(task.get("status", ""), "进行中")
    fm["status"] = new_status_label
    fm["updated"] = datetime.now().strftime("%Y-%m-%d")
    if task.get("deadline"):
        fm["deadline"] = task["deadline"]
    if "category" in task:
        fm["category"] = task["category"]
    if task.get("progress") is not None:
        fm["progress"] = int(task["progress"])
    # Tags: prepend category tag.
    new_tags = list(task.get("tags") or [])
    cat_label = CATEGORY_LABELS.get(task.get("category", ""), DEFAULT_CATEGORY_LABEL)
    if cat_label not in new_tags:
        new_tags.insert(0, cat_label)
    fm["tags"] = new_tags
    # Update milestones section in body if present in patch.
    milestones = task.get("milestones")
    if milestones is not None:
        body = _update_milestones_section(body, milestones)
    # Update logs section in body if present in patch.
    logs = task.get("logs")
    if logs is not None:
        body = _update_logs_section(body, logs)
    try:
        write_frontmatter(target, fm, body)
    except OSError as exc:
        print(f"[server] mirror write failed: {exc}", file=sys.stderr)
        return "write_error"
    return "ok"


def _update_milestones_section(body: str, milestones: list) -> str:
    """Replace or insert '## 里程碑' section in the markdown body."""
    block_lines = ["## 里程碑", ""]
    for m in milestones:
        name = m.get("name", "")
        date = m.get("date", "")
        if name:
            block_lines.append(f"- {date} {name}".strip())
    new_section = "\n".join(block_lines)
    pattern = re.compile(r"##\s*里程碑.*?(?=\n## |\Z)", re.DOTALL)
    if pattern.search(body):
        body = pattern.sub(new_section + "\n\n", body)
    else:
        body = body.rstrip() + "\n\n" + new_section + "\n"
    return body


def _update_logs_section(body: str, logs: list) -> str:
    """Replace or insert '## 变更日志' section in the markdown body."""
    block_lines = ["## 变更日志", ""]
    for l in logs:
        date = l.get("date", "")
        content = l.get("content", "")
        if content:
            block_lines.append(f"- **{date}**: {content}")
    new_section = "\n".join(block_lines)
    pattern = re.compile(r"##\s*变更日志.*?(?=\n## |\Z)", re.DOTALL)
    if pattern.search(body):
        body = pattern.sub(new_section + "\n\n", body)
    else:
        body = body.rstrip() + "\n\n" + new_section + "\n"
    return body


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

HAS_WATCHDOG = False


def main(argv: list[str]) -> int:
    global HAS_WATCHDOG
    port = DEFAULT_PORT
    if len(argv) > 1:
        try:
            port = int(argv[1])
        except ValueError:
            print(f"Invalid port: {argv[1]}", file=sys.stderr)

    # Initial scan + cache persistence.
    initial = CACHE.get(force=True)
    print(
        f"[server] initial scan: {len(initial)} tasks under "
        f"{OBSIDIAN_TASK_DIR}",
        file=sys.stderr,
    )

    try:
        _t = _try_enable_watchdog()
        HAS_WATCHDOG = _t is not None
    except Exception:
        traceback.print_exc()
        HAS_WATCHDOG = False

    # Background poller as a safety net even when watchdog fires
    # (covers cases where the editor uses atomic save with rename).
    def poller() -> None:
        last = 0.0
        while True:
            time.sleep(POLL_INTERVAL)
            try:
                if not OBSIDIAN_TASK_DIR.exists():
                    continue
                latest = max(
                    (p.stat().st_mtime for p in OBSIDIAN_TASK_DIR.glob("*.md")),
                    default=0.0,
                )
                if latest > last + 0.001:
                    with CACHE._lock:
                        CACHE._loaded_at = 0  # invalidate
                    last = latest
            except Exception:
                traceback.print_exc()

    threading.Thread(target=poller, daemon=True).start()

    try:
        httpd = ThreadingHTTPServer(("0.0.0.0", port), KanbanHandler)
    except OSError as exc:
        print(f"Failed to bind :{port} - {exc}", file=sys.stderr)
        return 1
    print(
        f"[server] kanban dashboard listening on http://localhost:{port}",
        file=sys.stderr,
    )
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[server] shutting down...", file=sys.stderr)
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
