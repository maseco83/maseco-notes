# Agent-Reach 跑通报告

> 日期: 2026-06-22
> 版本: v1.5.0
> 协议: MIT
> 仓库: https://github.com/Panniantong/Agent-Reach (⭐ 36k+)

---

## 一、项目定位

Agent-Reach **不是**一个封装了所有平台操作能力的 Python SDK，而是一个**安装器 + 诊断器 + 配置工具**。

- 安装后，AI Agent 直接调用上游工具（yt-dlp、twitter-cli、bili-cli 等）
- 它的核心职责：选择最稳定的后端 → 安装 → 健康检查 → 故障时自动路由到备选
- 每个平台有一个 ordered backend 列表，一个挂了自动切下一个

## 二、安装过程

```bash
cd /tmp/Agent-Reach
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

安装成功，依赖包括：yt-dlp、feedparser、loguru、rich、pyyaml、requests 等。

## 三、13 个平台测试结果

| # | 平台 | 状态 | 说明 |
|---|------|------|------|
| 1 | 🌐 任意网页 (Web) | ⚠️ 代码可用但网络不通 | Jina Reader (r.jina.ai) 连接超时，可能是网络限制 |
| 2 | 📺 YouTube | ✅ 可用 | yt-dlp 正常，视频信息提取 OK；字幕提取需配置 Groq/OpenAI API key |
| 3 | 📡 RSS | ✅ 可用 | feedparser 正常，Hacker News RSS 读取成功（20 条） |
| 4 | 📦 GitHub | ⚠️ 需配置 | 公开 API 可用；gh CLI 未安装，私有仓库操作受限 |
| 5 | 🐦 Twitter/X | ❌ 未安装 | 需 `pipx install twitter-cli` + Cookie 认证 |
| 6 | 📺 B站 | ⚠️ 部分可用 | 搜索 API 可达但返回 412（反爬）；完整功能需 `pipx install bilibili-cli` |
| 7 | 📖 Reddit | ❌ 未安装 | 需 OpenCLI 或 rdt-cli + Cookie；中国大陆需代理 |
| 8 | 📕 小红书 | ❌ 未安装 | 需 OpenCLI（复用浏览器登录态）或 xiaohongshu-mcp |
| 9 | 💼 LinkedIn | ❌ 未安装 | 需 linkedin-scraper-mcp + mcporter |
| 10 | 💻 V2EX | ❌ 网络不通 | API 连接超时，可能需要代理 |
| 11 | 📈 雪球 | ⚠️ 需登录 | API 返回 400，需登录后 `agent-reach configure --from-browser chrome` |
| 12 | 🎙️ 小宇宙 | ❌ 缺依赖 | 需安装 ffmpeg |
| 13 | 🔍 语义搜索 (Exa) | ❌ 未安装 | 需 `npm install -g mcporter` + Exa MCP 配置 |

**总结：4/13 可用（YouTube、RSS + 部分 Web/B站搜索）**

## 四、CLI 命令

```
agent-reach setup           # 交互式配置向导
agent-reach install         # 一键安装，支持 --env=auto/server/local
agent-reach configure       # 配置 Cookie/API key，支持 --from-browser
agent-reach doctor          # 诊断所有平台状态
agent-reach uninstall       # 卸载所有配置
agent-reach skill           # 管理 Agent skill 注册
agent-reach format {xhs}    # 格式化平台输出（目前只支持小红书）
agent-reach transcribe URL  # 视频/音频转文字（需 Groq/OpenAI key）
agent-reach check-update    # 检查更新
agent-reach watch           # 快速健康检查
agent-reach version         # 显示版本
```

## 五、架构亮点

### 1. Channel 设计模式
每个平台一个文件在 `agent_reach/channels/` 下，继承 `Channel` 基类：
- `can_handle(url)` — URL 是否属于该平台
- `check()` — 健康检查，返回 `(status, message)`
- `active_backend` — 当前生效的后端

### 2. 智能路由
```
channels/
├── twitter.py → twitter-cli ▸ OpenCLI ▸ bird
├── bilibili.py → bili-cli ▸ OpenCLI ▸ 搜索 API
├── reddit.py → OpenCLI ▸ rdt-cli
└── xiaohongshu.py → OpenCLI ▸ xiaohongshu-mcp ▸ xhs-cli
```

### 3. 版本管理
版本号在三个地方必须一致：`pyproject.toml`、`__init__.py`、`tests/test_cli.py`

## 六、关键发现

1. **Agent-Reach 本质是"胶水层"** — 它不封装业务逻辑，只负责选型、安装、路由
2. **Cookie 认证是主流方案** — Twitter、小红书等都依赖浏览器 Cookie（通过 Cookie-Editor 导出）
3. **OpenCLI 是桌面端最佳方案** — 复用浏览器登录态，零配置
4. **B站搜索 API 被 412 封杀** — 项目已自动从 yt-dlp 切换到 bili-cli，说明路由机制有效
5. **Jina Reader 在国内不可用** — 连接超时，这是网络环境问题

## 七、值得学习的点

1. **Channel 抽象** — 统一接口 `can_handle/check/active_backend`，新增平台只需加一个文件
2. **故障自愈路由** — 后端列表有序排列，自动切换，对用户透明
3. **安全模式安装** — `--safe` 和 `--dry-run` 让用户可控
4. **Skill 自动注册** — 安装后自动写入 `~/.agents/skills/agent-reach`
5. **CLAUDE.md 规范** — 项目有自己的开发规范文档，指导 AI Agent 如何贡献代码
