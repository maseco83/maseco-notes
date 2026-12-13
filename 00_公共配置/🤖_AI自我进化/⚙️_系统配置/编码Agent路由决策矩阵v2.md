---
title: 编码 Agent 路由决策矩阵 v2
type: 系统配置
created: 2026-07-18
last_updated: 2026-07-18
---

# 编码 Agent 路由决策矩阵 v2

## 📊 工具全景盘点（2026-07-18 实测）

| 工具 | 状态 | 模型 | 成本 | 独特能力 | 限制 |
|------|------|------|------|---------|------|
| **Reasonix** | ✅ 可用 | DeepSeek V4-Flash | ¥0.0004/次 | Prefix-cache 99%+, `run` 一行搞定, MCP 生态 | 仅 DeepSeek, 无桌面 GUI 操控 |
| **OpenCode** | ✅ 可用 | DeepSeek/MiniMax/Agnes | ¥0.14/M起 | 多 provider, `run` 一行搞定, 多 agent(build/plan) | 无缓存优化, 略贵 |
| **Codex CLI** | ⚠️ 需桌面代理 | DeepSeek V4-Flash | ¥0.14/M | OpenAI 生态, sandbox 安全 | 需 Codex Desktop 运行 proxy, CLI 单独跑不通 |
| **Claude Code** | ❌ 未安装 | Sonnet/Opus/Haiku | $3-15/M | 最强工程能力, print mode, hooks, skills | 未安装, Anthropic 付费 |

## 🎯 核心原则

**Hermes = 编排层，Coding Agent = 执行层。** 我不自己写代码。

## 📋 路由决策树

```
用户提出工程需求
  │
  ├─ 简单代码生成（单文件/脚本/函数）
  │   └─ → Reasonix run（¥0.0004, 最快最便宜）
  │
  ├─ 多文件编辑/重构
  │   └─ → Reasonix run（缓存命中高, 成本低）
  │
  ├─ 需要中文代码/注释
  │   └─ → OpenCode --model minimax/MiniMax-M3
  │
  ├─ 复杂多步工程（>10步/大型重构）
  │   └─ → OpenCode --model deepseek/deepseek-v4-pro
  │
  ├─ 需要 sandbox 安全执行
  │   └─ → Codex（需先启动 Codex Desktop）
  │
  ├─ 需要 Claude Code 专属能力（hooks/skills/agents）
  │   └─ → 安装 Claude Code 后再用
  │
  └─ 代码审查/PR review
      ├─ 本地 diff → Reasonix run（便宜快速）
      └─ 远程 PR → OpenCode pr 或 Codex review
```

## 💡 选择逻辑详解

### 首选 Reasonix 的场景（80% 情况）

**为什么优先？**
1. **极低成本**：¥0.0004/次（缓存命中 99%+）
2. **极简调用**：`reasonix run "任务"` 一行搞定
3. **DeepSeek V4-Flash 够用**：对大多数工程任务，Flash 比 Pro 便宜 20 倍且质量接近
4. **MCP 生态**：可扩展外部工具

**具体场景**：
- 写单个函数/脚本
- 修改现有文件
- 批量搜索替换
- 简单代码审查
- 配置文件编写

### 次选 OpenCode 的场景（15% 情况）

**什么时候用 OpenCode？**
1. **需要中文优化**：MiniMax M3 中文代码/注释更好
2. **需要多 provider**：DeepSeek/MiniMax/Agnes 灵活切换
3. **复杂多步任务**：OpenCode 的 build/plan agent 模式更适合大型重构
4. **需要交互式 TUI**：后台 PTY 模式可多轮对话

**具体场景**：
- 中文项目代码生成
- 大型重构（需要 plan agent 先规划）
- 需要特定 provider 的场景

### Codex 的场景（5% 情况）

**什么时候用 Codex？**
1. **需要 sandbox 隔离**：Codex 的沙箱机制更安全
2. **OpenAI 生态集成**：GitHub integration 等
3. **Codex Desktop 正在运行**：proxy 可用时

**注意**：Codex CLI 需要 Codex Desktop 运行的本地 proxy（port 57321），单独 CLI 调用会失败。

## 🔄 与分层策划的协同

分层策划（layered-planning）的 4 层流程如何分配工具：

| 层 | 推荐工具 | 理由 |
|----|---------|------|
| 分析层 | Reasonix run（便宜） | 读文件+分析不需要强推理 |
| 规划层 | OpenCode --model deepseek-v4-pro | 唯一需要强推理的层 |
| 执行层 | Reasonix run（便宜） | 按计划执行 |
| 验证层 | Reasonix run（便宜） | 测试是机械性工作 |

## ⚠️ Pitfalls

1. **Codex 单独 CLI 跑不通**：需要 Codex Desktop 运行 proxy。如果桌面版没开，用 Reasonix 替代
2. **Claude Code 未安装**：如果用户要求用 Claude Code，先安装再执行
3. **不要混用**：同一任务只用一个工具，不要在 Reasonix 和 OpenCode 之间来回切换
4. **OpenCode 的 `/exit` 不是有效命令**：用 Ctrl+C 退出
5. **Reasonix 的 `--dir` 是必需的**：否则文件操作从当前目录解析
6. **缓存依赖**：Reasonix 的低价依赖 prefix-cache，同一 `--dir` 连续调用效果最好

## 📈 成本对比（100 次任务）

| 工具 | 总成本 | 单次平均 |
|------|--------|---------|
| Reasonix | ¥0.04-0.36 | ¥0.0004-0.0036 |
| OpenCode (Flash) | ¥14-28 | ¥0.14-0.28 |
| OpenCode (Pro) | ¥87-174 | ¥0.87-1.74 |
| Codex | ¥14-28 | ¥0.14-0.28 |
| Claude Code (Sonnet) | $30-150 | $0.30-1.50 |

**结论**：Reasonix 是成本最优选择，OpenCode 是能力补充。
