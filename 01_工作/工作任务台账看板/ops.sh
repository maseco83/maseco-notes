#!/bin/bash
# Hermes 任务看板 - 运维快捷操作脚本
# 用法: ./ops.sh [command]

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SYNC_SCRIPT="$SCRIPT_DIR/_scripts/sync_dashboard.py"
VAULT="/Users/xsx/maseco-notes/maseco-notes"

usage() {
    echo "Hermes 任务看板运维工具"
    echo ""
    echo "用法: ./ops.sh <命令>"
    echo ""
    echo "命令:"
    echo "  sync          刷新看板统计数据"
    echo "  archive       自动归档完成>7天的任务"
    echo "  backup        备份所有任务卡片"
    echo "  report        生成每日巡检报告"
    echo "  full          执行全部操作"
    echo "  list          列出所有任务卡片"
    echo "  stats         显示详细统计"
    echo "  new <name>    新建任务卡片"
    echo "  status <id> <s>  更新任务状态 (task-XX status)"
    echo "  stop          停止所有 Hermes 服务"
    echo "  restart       重启 Hermes 服务"
    echo "  purge-cache   清空运行缓存"
    echo "  reset-db      重置本地数据库（保留 Obsidian）"
    echo "  help          显示此帮助"
    echo ""
}

case "$1" in
    sync)
        python3 "$SYNC_SCRIPT" sync
        ;;
    archive)
        python3 "$SYNC_SCRIPT" archive
        ;;
    backup)
        python3 "$SYNC_SCRIPT" backup
        ;;
    report)
        python3 "$SYNC_SCRIPT" report
        ;;
    full)
        python3 "$SYNC_SCRIPT" full
        ;;
    list)
        echo "=== 所有任务卡片 ==="
        for f in "$VAULT/01_工作/📋_任务卡片"/*.md; do
            name=$(basename "$f" .md)
            status=$(grep '^status:' "$f" 2>/dev/null | head -1 | awk '{print $2}')
            deadline=$(grep '^deadline:' "$f" 2>/dev/null | head -1 | cut -d' ' -f2-)
            echo "  $name | $status | $deadline"
        done
        ;;
    stats)
        echo "=== 任务统计 ==="
        python3 "$SYNC_SCRIPT" sync 2>&1 | grep -A1 "统计"
        ;;
    new)
        if [ -z "$2" ]; then
            echo "❌ 请提供任务名称"
            echo "用法: ./ops.sh new '任务名称'"
            exit 1
        fi
        TEMPLATE="$SCRIPT_DIR/_templates/task-template.md"
        COUNT=$(ls "$VAULT/01_工作/📋_任务卡片"/*.md 2>/dev/null | wc -l | tr -d ' ')
        NEXT=$((COUNT + 1))
        PADDED=$(printf "%02d" $NEXT)
        SAFE_NAME=$(echo "$2" | tr ' ' '_')
        DEST="$VAULT/01_工作/📋_任务卡片/task-${PADDED}_${SAFE_NAME}.md"
        
        if [ -f "$DEST" ]; then
            echo "❌ 文件已存在: $DEST"
            exit 1
        fi
        
        sed -e "s/{{task-name}}/$2/g" \
            -e "s/{{task-id}}/task-${PADDED}/g" \
            -e "s/{{date:YYYY-MM-DD}}/$(date +%Y-%m-%d)/g" \
            -e "s/{{date:YYYY-MM}}/$(date +%Y-%m)/g" \
            "$TEMPLATE" > "$DEST"
        
        echo "✅ 新建任务: $2 → $DEST"
        ;;
    status)
        if [ -z "$2" ] || [ -z "$3" ]; then
            echo "❌ 请提供任务编号和状态"
            echo "用法: ./ops.sh status task-01 进行中"
            exit 1
        fi
        TASK_FILE="$VAULT/01_工作/📋_任务卡片/${2}_*.md"
        FILE=$(ls $TASK_FILE 2>/dev/null | head -1)
        if [ -z "$FILE" ]; then
            echo "❌ 未找到任务: $2"
            exit 1
        fi
        # 更新 frontmatter status
        sed -i '' "s/^status: .*/status: $3/" "$FILE"
        # 更新 updated 时间
        sed -i '' "s/^updated: .*/updated: $(date +%Y-%m-%d)/" "$FILE"
        echo "✅ 更新 $2 状态为: $3"
        ;;
    stop)
        echo "🛑 停止 Hermes 服务..."
        # launchctl unload 会在 launchd plist 配置后使用
        echo "提示: 使用 'launchctl unload ~/Library/LaunchAgents/com.hermes.agent.plist' 停止服务"
        ;;
    restart)
        echo "🔄 重启 Hermes 服务..."
        echo "提示: 使用 launchctl 管理: unload → load"
        ;;
    purge-cache)
        echo "🧹 清理运行缓存..."
        CACHE_DIR="$SCRIPT_DIR/cache"
        if [ -d "$CACHE_DIR" ]; then
            rm -rf "$CACHE_DIR"/*
            echo "✅ 缓存已清理"
        else
            echo "ℹ️  无缓存目录"
        fi
        ;;
    reset-db)
        echo "⚠️  警告: 这将清空本地 SQLite 数据库"
        echo "   Obsidian 原始文档不会被删除"
        read -p "确定继续? (y/N): " confirm
        if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
            DB_FILE="$SCRIPT_DIR/data/hermes_task_db.sqlite"
            if [ -f "$DB_FILE" ]; then
                rm -f "$DB_FILE"
                echo "✅ 数据库已重置"
            else
                echo "ℹ️  数据库文件不存在"
            fi
        else
            echo "❌ 操作取消"
        fi
        ;;
    help|--help|-h)
        usage
        ;;
    *)
        echo "❌ 未知命令: $1"
        echo ""
        usage
        exit 1
        ;;
esac
