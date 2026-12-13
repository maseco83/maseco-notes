---
title: MiniMax 端点切换 + soul 部署
type: 任务复盘
created: 2026-06-19
---

# 任务复盘 2026-06-19_0747_soul部署_minimax_cn

## 基本信息
- **日期**：2026-06-19
- **任务关键词**：soul.md 重写 + minimax 端点配置
- **所属领域**：工作💼（系统建设）
- **是否含图片**：否

## 复盘 5 行

1. **需求理解**：✅ 用户要 SOUL.md 改用 MiniMax，并明确"怎么改不报错"
2. **派单流转**：未派单（顶层系统建设）
3. **执行质量**：⚠️ 中间走了一段弯路——发现 Global 端点 401，必须改用 minimax_cn
4. **你的反馈**：用户纠正"我的 key 没有错"→ 我才意识到是端点问题不是 key 问题
5. **沉淀动作**："abab6.5 = MiniMax-M3 同义"写入架构文档；"Global 端点 key 401"写入禁项

## 详细复盘

### 🐛 关键 Bug 发现
通过读 hermes agent.log 发现：
```
agent.credential_pool: marking MINIMAX_API_KEY exhausted (status=401), rotating
agent.chat_completion_helpers: Fallback to minimax_cn/abab6.5
agent.chat_completion_helpers: Fallback activated: MiniMax-M3 → abab6.5
```
**结论**：用户每条消息实际跑的是 abab6.5 fallback，不是配的 MiniMax-M3。

### ✅ 解决
- 实测 `https://api.minimaxi.com/anthropic` 端点 → key 有效
- 实测 MiniMax-M3 / M2.7 / M2.5 / M2.1 全部可用
- 改 config.yaml provider: minimax → minimax_cn
- 重写 SOUL.md：去掉 qwen 系列，统一用 MiniMax 模型名

### 📊 数据
- 实测 8 个模型调用：100% 成功
- 修改 7 个文件（SOUL.md + 6 个 Obsidian 系统配置 + 1 备份）
- 备份：~/.hermes/SOUL.md.bak

### 🔄 沉淀动作
- ✅ "abab6.5 = MiniMax-M3" 写入禁项说明
- ✅ "minimax_cn 端点"作为默认配置固化
- ✅ 8 个角色模型分配全部实测通过
- ⚠️ **下次复盘需观察**：改 config.yaml 后是否真不再触发 fallback

### 💡 学到的
1. **不要被 provider 名字骗**——`minimax`（Global）和 `minimax_cn` 是不同端点
2. **用 abab6.5 也能跑**但日志混乱，统一用 MiniMax-M3
3. **底层 log 才是真相**——dump 显示的 provider 不一定就是实际跑的 provider
