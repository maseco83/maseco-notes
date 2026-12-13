#!/bin/bash
# 乐涵数学学习看板启动脚本
VAULT="/Users/xsx/maseco-notes/maseco-notes/02_学习/乐涵的笔记库"
PORT=8767

# 检查端口是否已被占用
if lsof -i :$PORT > /dev/null 2>&1; then
    echo "⚠️ 端口 $PORT 已被占用"
    echo "正在关闭旧服务..."
    lsof -ti :$PORT | xargs kill -9 2>/dev/null
    sleep 1
fi

# 启动HTTP服务
cd "$VAULT"
python3 -m http.server $PORT > /dev/null 2>&1 &
SERVER_PID=$!

echo "✅ 学习看板已启动 (PID: $SERVER_PID)"
echo "📊 访问地址: http://localhost:$PORT/学习看板.html"
echo "📖 按 Ctrl+C 停止服务"

# 等待2秒后打开浏览器
sleep 2
open "http://localhost:$PORT/学习看板.html"

# 保持运行
wait $SERVER_PID
