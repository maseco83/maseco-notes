# 🔧 Hermes 本地 Agent 运维手册

## 系统概览

| 项目 | 值 |
|------|-----|
| **Agent** | Hermes (Agnes-2.0-Flash) |
| **运行模式** | 纯本地离线 |
| **硬件** | Mac M1 Max, 64GB RAM |
| **Vault 路径** | `/Users/xsx/maseco-notes/maseco-notes/` |
| **任务看板** | `01_工作/工作任务台账看板/` |
| **任务卡片** | `01_工作/📋_任务卡片/` (37 张) |
| **调度引擎** | macOS launchd + Hermes cron |
| **Web 面板** | N/A (Hermes 原生对话界面) |

---

## 快捷操作指令

所有操作通过 `ops.sh` 脚本执行：

```bash
cd /Users/xsx/maseco-notes/maseco-notes/01_工作/工作任务台账看板

# 刷新看板统计
./ops.sh sync

# 自动归档完成>7天的任务
./ops.sh archive

# 备份所有任务卡片
./ops.sh backup

# 生成每日巡检报告
./ops.sh report

# 执行全部操作
./ops.sh full

# 列出所有任务
./ops.sh list

# 新建任务
./ops.sh new "任务名称"

# 更新任务状态
./ops.sh status task-01 已完成

# 清空缓存
./ops.sh purge-cache

# 重置数据库（保留 Obsidian）
./ops.sh reset-db
```

---

## Hermes 内置调度（cronjob）

Hermes 自带 cronjob 工具，可实现更灵活的定时任务：

```
# 示例：每天早上9点生成巡检报告
cronjob(action='create',
    schedule='0 9 * * *',
    prompt='运行 ./ops.sh report 生成今日巡检报告',
    name='每日巡检报告',
    workdir='/Users/xsx/maseco-notes/maseco-notes/01_工作/工作任务台账看板')

# 示例：每小时刷新看板
cronjob(action='create',
    schedule='0 * * * *',
    prompt='运行 ./ops.sh sync 刷新看板统计',
    name='看板刷新',
    workdir='/Users/xsx/maseco-notes/maseco-notes/01_工作/工作任务台账看板')

# 示例：每天凌晨2点归档
cronjob(action='create',
    schedule='0 2 * * *',
    prompt='运行 ./ops.sh archive 自动归档',
    name='任务归档',
    workdir='/Users/xsx/maseco-notes/maseco-notes/01_工作/工作任务台账看板')
```

查看已有调度：
```
cronjob(action='list')
```

停止调度：
```
cronjob(action='pause', job_id='JOB_ID')
```

---

## launchd 守护进程

### 安装开机自启
```bash
# 复制到 LaunchAgents
cp _scripts/com.hermes.task-sync.plist ~/Library/LaunchAgents/

# 加载服务
launchctl load ~/Library/LaunchAgents/com.hermes.task-sync.plist

# 查看状态
launchctl list | grep hermes

# 手动触发一次
launchctl start com.hermes.task-sync
```

### 停止/卸载
```bash
# 停止服务
launchctl stop com.hermes.task-sync

# 卸载（开机不再自启）
launchctl unload ~/Library/LaunchAgents/com.hermes.task-sync.plist
```

---

## 文件路径总览

| 路径 | 用途 |
|------|------|
| `01_工作/工作任务台账看板/` | 看板根目录 |
| `01_工作/📋_任务卡片/` | 任务卡片目录 (37张) |
| `01_工作/待办.md` | 统一待办清单 |
| `01_工作/工作任务台账看板/KANBAN.md` | 看板主页 |
| `01_工作/工作任务台账看板/_templates/` | 任务模板 |
| `01_工作/工作任务台账看板/_archive/` | 归档目录 |
| `01_工作/工作任务台账看板/_backup/` | 备份目录 |
| `01_工作/工作任务台账看板/_scripts/` | 运维脚本 |
| `01_工作/工作任务台账看板/ops.sh` | 快捷操作脚本 |
| `01_工作/工作任务台账看板/scheduler_config.yaml` | 调度配置 |

---

## 故障排查

### 端口冲突
Hermes 不需要端口（对话界面），无需担心。

### 权限不足
```bash
# 确保对 vault 有读写权限
chmod -R u+w /Users/xsx/maseco-notes/maseco-notes/01_工作/
```

### 任务卡片无法读取
- 检查 frontmatter 格式是否正确（`---` 分隔）
- 确保文件名不含特殊字符
- 运行 `./ops.sh list` 查看所有卡片状态

### 归档不生效
- 检查任务状态是否为 `已完成`
- 检查创建时间是否 >7 天
- 手动检查 `_archive/` 目录权限

### 备份失败
- 确保 `_backup/` 目录存在
- 检查磁盘空间：`df -h /`

---

## 资源分配

| 参数 | 值 | 说明 |
|------|-----|------|
| MAX_MEMORY_GB | 48 | 64GB 系统的 75% |
| CACHE_POOL_SIZE | 16 | 缓存池 |
| WORKER_NUM | 4 | 并发 Worker |
| LOG_RETENTION | 90天 | 日志保留期 |

---

## 与 Obsidian 的联动

### 双向同步机制
1. **Obsidian → Hermes**: 你在 Obsidian 中编辑任务卡片，Hermes 通过文件系统读取
2. **Hermes → Obsidian**: Hermes 通过 `write_file` / `patch` 工具直接修改 Markdown 文件

### 支持的语法
- ✅ YAML frontmatter (`---` 包裹的键值对)
- ✅ Dataview 查询 (` ```dataview ... ``` `)
- ✅ Tasks 插件语法 (`- [ ] 任务名`)
- ✅ 标准 Markdown 格式

### 最佳实践
- 在 Obsidian 中直接编辑任务卡片 → Hermes 自动感知
- 让 Hermes 批量操作 → 通过 `ops.sh` 脚本
- 避免同时修改同一文件 → 串行操作

---

## 版本信息

- **创建日期**: 2026-07-20
- **Hermes 版本**: Desktop v1.17.15+
- **脚本版本**: v1.0
- **Python 版本**: 3.11 (Hermes venv)
