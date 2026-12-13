#!/bin/bash
# Hermes 任务看板启动脚本 - 带 Watchdog 双向同步
# 用法: 双击运行，或在终端执行 ./start.command

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PORT=8766

echo "🚀 启动 Hermes 任务看板..."
echo "📁 目录: $SCRIPT_DIR"
echo "🌐 访问: http://localhost:$PORT"
echo ""

# 清理旧进程
kill $(lsof -ti :$PORT 2>/dev/null) 2>/dev/null

# 启动 Python 服务器
cd "$SCRIPT_DIR"
python3 server.py --port $PORT --data-dir "$SCRIPT_DIR" &
SERVER_PID=$!

echo "✅ 服务器已启动 (PID: $SERVER_PID)"
echo "   按 Ctrl+C 停止"
echo ""

# 等待服务器就绪
sleep 2
if curl -s --connect-timeout 2 http://localhost:$PORT > /dev/null 2>&1; then
    echo "📊 服务正常响应!"
    echo ""
    # 自动打开浏览器
    open "http://localhost:$PORT"
else
    echo "⚠️  服务器启动较慢，请手动打开: http://localhost:$PORT"
fi

echo ""
echo "💡 提示: 关闭终端不会停止服务"
echo "   停止服务: kill $SERVER_PID 或 lsof -ti :$PORT | xargs kill"
