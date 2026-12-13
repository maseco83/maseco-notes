# 任务管理Skill更新记录（2026-09-02）

## 发现的问题

**Bug**: 使用 substring 匹配任务ID时，`'task-11' in t['id']` 会错误地匹配到 task-110, task-111, task-112... 等所有包含该子串的任务。

**根因**: 没有精确判断任务ID前缀。

**本次会话中的影响**:
- 误将 task-110~118 的状态修改为 done
- 误将 task-11 标记为已完成（实际是 task-118）
- 需要多次修正恢复正确状态

## 修复方案

**必须使用精确匹配**：

```python
# ❌ 错误
if 'task-11' in t['id']:
    ...

# ✅ 正确 - 方法1: 精确比较
if t['id'] == 'task-11_xxx':
    ...

# ✅ 正确 - 方法2: 前缀匹配
if t['id'].startswith('task-11_'):
    ...

# ✅ 正确 - 方法3: 正则
import re
if re.match(r'^task-11_', t['id']):
    ...
```

## Skill 状态

- **当前状态**: user-owned，无法自动patch
- **建议操作**: `hermes curator adopt task-management` 以启用自动维护
- **临时方案**: 在写脚本时手动添加精确匹配校验

---
*生成时间: 2026-09-02*
