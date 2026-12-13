---
title: 工作任务看板
updated: 2026-07-20
---

# 📋 工作任务看板

> 最后更新：2026-07-21 00:01 23:01 22:01 19:19 15:48 15:47 15:39 15:37 | 任务卡片总数：0

## 统计概览

<!-- 由 _scripts/sync_dashboard.py 自动生成 -->
- **进行中**：0
- **已完成**：0
- **逾期**：0
- **本周截止**：待刷新

## 快速操作

| 操作 | 方法 |
|------|------|
| 新建任务 | 复制 `_templates/task-template.md` → `📋_任务卡片/task-NN_名称.md` |
| 更新状态 | 编辑任务卡片 frontmatter `status` 字段 |
| 归档任务 | 移动已完成 >7 天的卡片到 `_archive/` |
| 刷新看板 | 运行 `python3 _scripts/sync_dashboard.py` |
| 备份任务 | 运行 `python3 _scripts/backup_tasks.sh` |

## 任务列表

<!-- 由 Dataview 自动聚合 -->
```dataview
TABLE status AS 状态, priority AS 优先级, deadline AS 截止, updated AS 更新
FROM "01_工作/📋_任务卡片"
SORT created DESC
```

## 本月任务（{{date:YYYY-MM}}）

```dataview
TABLE status, deadline
FROM "01_工作/📋_任务卡片"
WHERE month = "{{date:YYYY-MM}}"
SORT created DESC
```

## 逾期任务 ⚠️

```dataview
TABLE status, priority
FROM "01_工作/📋_任务卡片"
WHERE deadline != null AND deadline != ""
  AND date(deadline) < date(today)
  AND status != "已完成"
SORT deadline ASC
```

## 归档历史

归档的任务存放在 `_archive/`，按月份子目录存放。
