---
title: Reasonix工程执行手册
type: 系统配置
created: 2026-07-18
last_updated: 2026-07-18
---

# Reasonix 工程执行手册

## 🎯 定位

L2 工程执行层，负责所有代码/文件/工程类任务。Hermes（Agnes）不自己写代码。

## 📍 安装位置

- **Desktop App**: `/Applications/Reasonix.app` (v1.17.15)
- **CLI Binary**: `~/.local/bin/reasonix`
- **Config**: `~/.reasonix/.env` (DeepSeek API Key)
- **Sessions**: `~/.reasonix/projects/-Users-xsx/sessions/`

## 🔧 调用方式

### 默认调用（Hermes → Reasonix）

```bash
~/.local/bin/reasonix run --max-steps 10 --dir /path/to/project "任务描述"
```

### 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--max-steps` | 10 | 工具调用轮数上限 |
| `--dir` | 当前目录 | 项目根目录（必需用于文件操作） |
| `--model` | reasonix.toml 中的 default_model | 指定 provider |
| `--profile` | balanced | economy / balanced / delivery |
| `--metrics` | 无 | 输出成本统计 JSON |

### 超时设置

- `terminal(timeout=300)` — 复杂工程任务
- `terminal(timeout=60)` — 简单代码生成

## 💰 成本数据

| 任务类型 | 成本范围 | 缓存命中率 |
|----------|---------|-----------|
| 简单代码生成 | ¥0.0004-0.001 | 99%+ |
| 多文件编辑 | ¥0.001-0.005 | 95%+ |
| 代码审查 | ¥0.002-0.008 | 90%+ |
| 复杂重构 | ¥0.01-0.05 | 85%+ |

## 📋 任务分类

### 必须走 Reasonix 的任务
- 写代码（Python/JS/HTML/Go/Java 等）
- 修改现有代码
- 文件批量编辑/重构
- 代码审查
- 脚本编写
- 调试 bug
- HTML/CSS 页面制作

### Hermes 可以直接做的
- 文件读写（小文件）
- 文件搜索（grep/rg）
- 终端命令执行
- 代码执行（简单 Python）
- 图片/截图理解

## ⚠️ Pitfalls

1. **`--dir` 是必需的**：否则文件操作在当前目录解析，可能写错地方
2. **不要并发**：同一 `--dir` 不能同时跑多个 `reasonix run`
3. **Chinese 支持**：直接传中文任务描述，无需翻译
4. **超时处理**：超过 300s 的长任务需要设更高 timeout
5. **Session 隔离**：`reasonix run` 是独立的，不影响 Desktop 中的会话
6. **缓存依赖**：同一 `--dir` 连续调用缓存命中率极高，放心多用

## 🔄 与 Hermes 协作流程

```
用户提出工程需求
    ↓
L0 判断：是否为代码/文件类任务？
    ├─ 否 → Hermes 直接处理
    └─ 是 → 调用 reasonix run
              ↓
         Reasonix 执行工程任务
              ↓
         返回结果给 Hermes
              ↓
         L0 验收结果
              ↓
         交付用户
```

## 📊 监控

每次 `reasonix run` 后可查看：
- 输出中的 token 数和成本（¥）
- `--metrics` 输出的详细统计
- `~/.reasonix/projects/-Users-xsx/sessions/` 中的会话记录
