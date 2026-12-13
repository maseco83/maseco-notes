# 🤖 Hermes 模型配置指南

> 创建时间：2026-08-27  
> 适用环境：Hermes Agent + OpenRouter API  
> 核心原则：Agnes 默认 + OpenRouter 免费模型按需切换

---

## 📋 快速参考卡

| 场景 | 模型 ID | 切换命令 | 备注 |
|------|---------|----------|------|
| **日常对话/编程** | `agnes` | `hermes config set model.provider agnes` | 无限制、秒级响应 ✅默认 |
| **深度推理/复杂规划** | `nvidia/nemotron-3-ultra-550b-a55b:free` | `hermes config set model.default nvidia/nemotron-3-ultra-550b-a55b:free` | GPQA 86.7%，1M 上下文，2-3分钟响应 |
| **数学计算** | `z-ai/glm-5.2:free` | `hermes config set model.default z-ai/glm-5.2:free` | AIME 99.2%，最强数学 |
| **中文公文** | `minimax/minimax-m3:free` | `hermes config set model.default minimax/minimax-m3:free` | 中文最强，多模态 |
| **图片理解** | `google/gemma-4-31b-it:free` | `hermes config set model.default google/gemma-4-31b-it:free` | Google 多模态 |
| **编程专用** | `poolside/laguna-s-2.1:free` | `hermes config set model.default poolside/laguna-s-2.1:free` | 代码生成优化 |
| **兜底自动** | `openrouter/free` | `hermes config set model.default openrouter/free` | 自动路由到可用免费模型 |

---

## 🔧 完整配置步骤

### 1. 查看当前配置
```bash
hermes config show
```
输出示例：
```
Model:        {'base_url': 'https://openrouter.ai/api/v1', 'default': 'nvidia/nemotron-3.5-lightning:free', 'provider': 'openrouter'}
```

### 2. 切换模型（按场景）

#### 切换到 OpenRouter 模式
```bash
hermes config set model.provider openrouter
hermes config set model.base_url "https://openrouter.ai/api/v1"
```

#### 切换到 Agnes 模式（推荐日常使用）
```bash
hermes config set model.provider agnes
hermes config set model.base_url "https://api.agnes-ai.cn/v1"
hermes config set model.default agnes-2.5-flash
```

#### 切换 OpenRouter 免费模型
```bash
# 深度推理（Nemotron 3 Ultra）
hermes config set model.default nvidia/nemotron-3-ultra-550b-a55b:free

# 数学计算（GLM 5.2）
hermes config set model.default z-ai/glm-5.2:free

# 中文公文（MiniMax M3）
hermes config set model.default minimax/minimax-m3:free

# 图片理解（Gemma 4 31B）
hermes config set model.default google/gemma-4-31b-it:free

# 编程专用（Laguna S-2.1）
hermes config set model.default poolside/laguna-s-2.1:free
```

### 3. 验证配置
```bash
hermes status
```
或直接在对话中测试：
```
你好，请介绍一下你自己
```

---

## 🆓 OpenRouter 免费模型列表（20个）

| 模型 ID | 上下文 | 能力特点 |
|---------|--------|----------|
| `nvidia/nemotron-3-ultra-550b-a55b:free` | 1M | 最强免费模型，GPQA 86.7%，Agent 专用 |
| `nvidia/nemotron-3.5-lightning:free` | 1M | 快速响应，适合日常对话 |
| `minimax/minimax-m3:free` | 1M | 中文最强，多模态支持 |
| `z-ai/glm-5.2:free` | 256K | 中国团队，数学 AIME 99.2% |
| `google/gemma-4-31b-it:free` | 262K | Google 多模态，支持图片 |
| `poolside/laguna-s-2.1:free` | 262K | 编程专用，SWE-bench 78.5% |
| `openrouter/free` | 200K | 自动路由到可用免费模型 |

**其他免费模型：**
- `cohere/north-mini-code:free`（256K）- 编程辅助
- `dots-studio/dots-3-note-preview:free`（512K）- 笔记处理
- `nvidia/nemotron-3-super-120b-a12b:free`（262K）- 平衡型
- `thinkingmachines/inkling:free`（1M）- 推理专用
- `minimax/minimax-m2.7:free`（196K）- 中文对话

---

## ⚠️ 限额说明

| 限制类型 | 免费版 | 充值 $10 后 |
|----------|--------|-------------|
| **每日请求数** | 50 次（共享） | **1000 次（共享）** |
| **每分钟速率** | 20 次/分钟 | 20 次/分钟（不变） |
| **适用模型** | 所有 `:free` 模型共用额度 | 所有 `:free` 模型共用额度 |

**重要提示：**
- 50 次是**账号级别共享限额**，不是你选择的某个模型的限额
- 无论你用 Nemotron 还是 MiniMax M3，都算在这 50 次里
- 充值 $10 是**一次性**的，永久提升到 1000 次/天
- 充值后仍可使用免费模型，也可以调用付费模型

---

## 💰 充值 $10 OpenRouter 教程

### 为什么值得充值？
- 每日限额从 50 提升到 **1000 次**（20 倍）
- 一次性充值，**永久有效**，无需每月续费
- 可同时使用免费模型 + 付费模型（按 token 计费）
- 适合高频使用 Hermes 的用户

### 充值步骤
1. 打开浏览器访问：https://openrouter.ai/settings/billing
2. 登录你的 OpenRouter 账号（GitHub OAuth）
3. 点击 "Add credits"，输入 $10
4. 选择支付方式（信用卡/PayPal/加密货币）
5. 完成支付，额度立即生效

---

## 🔍 如何查看 OpenRouter 模型价格？

### 免费模型筛选
```
https://openrouter.ai/models?max_price=0
```
只显示免费模型（`:free` 后缀）

### 按上下文筛选
```
https://openrouter.ai/models?min_context_length=262144
```
只显示 262K+ 上下文的模型

---

## 🎯 实际使用场景示例

### 场景 1：日常编程任务
```bash
# 保持 Agnes 默认
hermes config set model.provider agnes
```

### 场景 2：复杂项目规划（如配电网部署计划）
```bash
# 切换到 Nemotron 3 Ultra
hermes config set model.default nvidia/nemotron-3-ultra-550b-a55b:free

# 完成任务后切回 Agnes
hermes config set model.provider agnes
```

### 场景 3：中文公文写作
```bash
# 切换到 MiniMax M3
hermes config set model.default minimax/minimax-m3:free

# 完成后切回
hermes config set model.provider agnes
```

### 场景 4：图片理解（如截图分析）
```bash
# 切换到 Gemma 4 31B
hermes config set model.default google/gemma-4-31b-it:free

# 完成后切回
hermes config set model.provider agnes
```

---

## 📊 Benchmark 对比（免费模型）

| 模型 | GPQA Diamond | SWE-bench | AIME 2026 | Intelligence Index |
|------|--------------|-----------|-----------|-------------------|
| **GLM 5.2** | 89% | 62.1% | **99.2%** | **51 (#1)** |
| **Nemotron 3 Ultra** | **86.7%** | **71.9%** | — | **48 (#2)** |
| MiniMax M3 | 93% | 80.5% | — | 44 (#3) |
| Gemma 4 31B | 84.3% | ~63% | 89.2% | — |
| Laguna S-2.1 | — | 78.5% | — | — |

**结论：**
- 数学竞赛 → GLM 5.2（AIME 99.2%）
- 综合推理 → Nemotron 3 Ultra（GPQA 86.7%）
- 中文公文 → MiniMax M3
- 图片理解 → Gemma 4 31B
- 编程专用 → Laguna S-2.1 或 Agnes

---

## 🔒 安全与隐私

- OpenRouter 不记录你的提示词（除非你开启训练数据共享）
- Agnes 直连 Sapiens AI API，数据不经第三方
- 敏感任务建议用 Agnes，避免经过 OpenRouter

---

## 📚 相关资源

- OpenRouter 官网：https://openrouter.ai
- OpenRouter 免费模型列表：https://openrouter.ai/models?max_price=0
- Hermes 文档：https://hermes-agent.nousresearch.com/docs
- Agnes API 文档：https://api.agnes-ai.cn/v1/docs

---

## 💡 最佳实践

1. **日常保持 Agnes 默认** —— 无限制、快速、编程强
2. **复杂任务切换到 Nemotron 3 Ultra** —— GPQA 86.7%，1M 上下文
3. **中文公文切换到 MiniMax M3** —— 中文最强
4. **用完限额后切回 Agnes** —— 避免 429 错误
5. **考虑充值 $10** —— 长期用户性价比最高

---

*最后更新：2026-08-27*
