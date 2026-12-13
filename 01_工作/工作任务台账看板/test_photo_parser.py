#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test suite for photo_parser.py"""

import json
import sys
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from photo_parser import (
    parse_text_blocks,
    parse_deadline,
    parse_checklist_line,
    find_similar_tasks,
    match_tasks,
    resolve_relative_date,
    parse_photo,
    infer_status,
)
from task_manager import kanban_get_all, infer_category

passed = 0
failed = 0


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        passed += 1
        print(f"  ✅ {name}")
    else:
        failed += 1
        print(f"  ❌ {name} — {detail}")


# ===================================================================
# Test 1: Deadline parsing
# ===================================================================
print("\n📅 Test 1: Deadline Parsing")
check("YYYY-MM-DD", parse_deadline("2026-07-25") == "2026-07-25", str(parse_deadline("2026-07-25")))
check("MM/DD", parse_deadline("7/25") is not None, str(parse_deadline("7/25")))
check("Relative: 明天", parse_deadline("明天去虎门") is not None, str(parse_deadline("明天去虎门")))
check("Relative: 下周一", parse_deadline("下周一开会") is not None, str(parse_deadline("下周一开会")))
check("Relative: 本周", parse_deadline("本周完成") is not None, str(parse_deadline("本周完成")))

# ===================================================================
# Test 2: Category inference (reuse task_manager's function)
# ===================================================================
print("\n📂 Test 2: Category Inference")
check("工作", infer_category("明天去虎门检查工作") == "work")
check("生活", infer_category("买电池和生活用品") == "life")
check("投资", infer_category("研究基金投资") == "invest")
check("副业", infer_category("闲鱼卖货") == "side")
check("学习", infer_category("阅读Python课程") == "study")
check("默认工作", infer_category("写报告") == "work")

# ===================================================================
# Test 3: Status inference
# ===================================================================
print("\n🏁 Test 3: Status Inference")
check("完成", infer_status("- [x] 完成任务") == "done")
check("进行中", infer_status("正在进行的项目") == "progress")
check("待开始", infer_status("- [ ] 新任务") == "backlog")
check("待开始2", infer_status("计划下周做") == "backlog")

# ===================================================================
# Test 4: Checklist line parsing
# ===================================================================
print("\n📝 Test 4: Checklist Line Parsing")
r = parse_checklist_line("- [ ] 去虎门检查 | 工作 | 7/25")
check("pipe-delimited", r is not None and r["title"] == "去虎门检查" and r["category"] == "work")

r = parse_checklist_line("- [x] 已完成 | 工作 | 2026-07-20")
check("checked status", r is not None and r["status"] == "done")

r = parse_checklist_line("- [ ] 买电池，生活，下周")
check("comma-delimited", r is not None and r["category"] == "life")

r = parse_checklist_line("- [ ] 明天去虎门检查")
check("natural-lang", r is not None and "虎门" in r["title"])

# ===================================================================
# Test 5: Multi-line text parsing
# ===================================================================
print("\n📄 Test 5: Multi-line Text Parsing")

# Checklist format
text1 = """- [ ] 去虎门检查 | 工作 | 7/25
- [x] 完成报告 | 工作 | 2026-07-20
- [ ] 买电池 | 生活 | 下周"""
tasks1 = parse_text_blocks(text1)
check("3 checklist items", len(tasks1) == 3)
check("first is work", tasks1[0]["category"] == "work" if tasks1 else False)
check("second is done", tasks1[1]["status"] == "done" if len(tasks1) > 1 else False)
check("third is life", tasks1[2]["category"] == "life" if len(tasks1) > 2 else False)

# Natural language
text2 = """明天去虎门检查
后天完成年度报告
下周买电池"""
tasks2 = parse_text_blocks(text2)
check("3 NL items", len(tasks2) == 3)

# Mixed format
text3 = """## 待办事项
- [ ] 去虎门检查 | 工作 | 7/25
备注：带上相机
- [ ] 买电池 | 生活 | 下周"""
tasks3 = parse_text_blocks(text3)
check("mixed: 2 tasks", len(tasks3) == 2)

# ===================================================================
# Test 6: Fuzzy matching
# ===================================================================
print("\n🔍 Test 6: Fuzzy Matching")
mock_tasks = [
    {"id": "t1", "title": "预装电表（虎门）视频会", "category": "work", "status": "progress"},
    {"id": "t2", "title": "完成2025年度报告", "category": "work", "status": "backlog"},
    {"id": "t3", "title": "安委会年度总结PPT", "category": "work", "status": "backlog"},
]

# Should match "预装电表" closely
matches = find_similar_tasks("预装电表虎门", mock_tasks, threshold=0.3)
check("fuzzy match works", len(matches) >= 1, f"got {len(matches)} matches")
if matches:
    score, task = matches[0]
    check("best match is t1", task["id"] == "t1", f"got {task['id']} with score {score}")

# Should match "年度报告"
matches2 = find_similar_tasks("2025年度报告", mock_tasks, threshold=0.3)
check("annual report match", len(matches2) >= 1, f"got {len(matches2)}")
if matches2:
    _, task = matches2[0]
    check("best is t2", task["id"] == "t2", f"got {task['id']}")

# ===================================================================
# Test 7: Full pipeline (dry-run)
# ===================================================================
print("\n🔄 Test 7: Full Pipeline (dry-run)")
result = parse_photo(
    "- [ ] 去虎门检查 | 工作 | 7/25\n- [ ] 买电池 | 生活 | 下周",
    dry_run=True,
)
check("pipeline returns parsed", len(result.get("parsed_tasks", [])) >= 1)
check("pipeline returns matches", "matches" in result)
check("pipeline returns sync_results", "sync_results" in result)

# ===================================================================
# Test 8: Kanban API connectivity
# ===================================================================
print("\n🌐 Test 8: Kanban API Connectivity")
try:
    tasks = kanban_get_all()
    check("API reachable", len(tasks) > 0, f"got {len(tasks)} tasks")
except Exception as e:
    check("API reachable", False, str(e))

# ===================================================================
# Test 9: Raw text input (no OCR)
# ===================================================================
print("\n📝 Test 9: Raw Text Input")
result2 = parse_photo("明天去虎门检查", parse_only=True)
check("raw text parsed", len(result2.get("parsed_tasks", [])) >= 1, f"got {len(result2.get('parsed_tasks', []))}")
if result2.get("parsed_tasks"):
    check("title extracted", "虎门" in result2["parsed_tasks"][0]["title"], result2["parsed_tasks"][0]["title"])

# ===================================================================
# Summary
# ===================================================================
print(f"\n{'='*50}")
print(f"  Results: {passed} passed, {failed} failed, {passed+failed} total")
print(f"{'='*50}")

sys.exit(0 if failed == 0 else 1)
