---
title: 05_cron配置 — 电力营商环境 Agent
type: cron-config
tags: [cron, 自动化, hermes, 副业, 定时任务, 每日素材, 滚动窗口]
created: 2026-06-21
last_updated: 2026-06-22（v2 - 加「每日素材」cron，D 方案）
status: v2
---

# hermes cron 配置 — 电力营商环境 Agent

> **目标**：把"收集 → 分析 → 写作 → 发布"4 步流程跑在 cron 上，**人保留在关键决策点**。
>
> v2 (2026-06-22)：**用户偏好改为「每日素材」**——每天 7:00 抓一次滚动 3 天的新素材,先有原料,再决定写不写、写啥。**v1 的"周更"思路作为兜底保留**(周流水线仍然在跑)。

## 一、cron 频率设计原则(2026-06-22 改为「日更 + 周流水线」双层)

| 阶段 | 频率 | 原因 |
|---|---|---|
| **每日素材收集** ⭐v2 | **每天 07:00** | 用户偏好改:先有原料,天天都有新鲜素材看(D 方案,见下) |
| **周总集** v1 保留 | 每周一 07:00 | **已删除**(v2 把周一总集合并到每日) |
| **分析 + 写作** | 每周四 07:00 | 给人工 review 留 1-2 天 |
| **发布** | 周五 09:00（人确认后） | 周五上午集中发布 |
| **月度复盘** | 每月最后一天 22:00 | 看评估数据、调 prompt |

### 为什么不只周更？(v1 的论证 + v2 的反驳)

v1 论证:
1. 电力政策不是每天都有——周更足够覆盖
2. 人工 review 不可省——日更做不到 100% review
3. 评估成本——每天跑 1 次评估 = 浪费钱
4. 稳定胜于产能——质量不达标反而掉粉

v2 反转(用户原话 2026-06-22:「我希望,定期任务,主要是先开展搜集素材的工作,每天跑一次,把素材先搜罗回来」):
- ✅ "周更足够覆盖"是**写稿逻辑**,不是**原料逻辑**——素材多多益善,**写作日(周四)才有得选**
- ✅ "人工 review 不可省"——每日 cron 产物是**结构化 md 报告**,不是文章,review 1 分钟的事(扫 3 条素材)
- ✅ "评估成本"——只对**素材**(轻量),不对**成稿**(重),成本可控
- ✅ "稳定胜于产能"——每日 cron 是**增量抓取**(去重),不会重复抓,不会污染选题库

**结论**:v1 的"周更"思路**用在成稿**是对的;v2 的"日更"思路**用在素材**也是对的。两层共存。

### 每日素材 vs 周总集 的区别

| 维度 | 每日素材(D 方案,2026-06-22) | 周总集(已删,v1) |
|---|---|---|
| 跑频 | 每天 07:00 | 周一 07:00 |
| 时间窗口 | **滚动 3 天** | 固定 14 天 |
| 文件 | `raw/YYYYMMDD_每日资料.md`(每天 1 个) | `raw/YYYYMMDD_本周资料.md` |
| 目标发布日锚 | **无**(纯原料) | 有(下周五) |
| 去重窗口 | 7 天 | 30 天 |
| 写入桶 | today / yesterday / day_before / drop | hot / warm / stale / drop |
| 用户用途 | **看今天/最近有什么新东西** | **看本周能写啥** |

### 为什么不只日更?(v2 的边界)

- **写稿**还是周四跑(每周 1 篇),**不是每天 1 篇**——质量 > 产能
- **发布**还是周五(用户集中发布日)
- **评估**还是月度(LLM-as-Judge 烧钱,不每日跑)

---

## 二、cron job 清单(v2:3 个,v1 的"周一总集"已删除)

### 2.0 ⭐v2 Job 0：每日素材收集（每天 07:00）

**触发时间**：`0 7 * * *`（每天 07:00）

**ID**:`0a76bac3e764`(2026-06-22 建)

**做什么**:
- 抓最近 3 天(滚动窗口)的电力营商环境素材
- 去重(与近 7 天每日文件对比)
- 元数据标记(publish_date / days_to_today / freshness: today/yesterday/day_before/drop)
- 输出 `raw/YYYYMMDD_每日资料.md`(每天 1 个,保留历史)

**Skills**:`obsidian, agentic-content-pipeline`(**不是** `web,file` —— 触发器 #29)

**Workdir**:`~/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent`

**可直接复制的命令**:

```bash
hermes cron create "0 7 * * *" \
  --name "powerbiz-daily-collect" \
  --deliver local \
  --skill obsidian \
  --skill agentic-content-pipeline \
  --workdir "/Users/xsx/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent" \
  --script powerbiz_daily_collect_prompt.sh
```

**输出位置**:
```
~/maseco-notes/.../AI-Agent/电力营商环境Agent/raw/20260622_每日资料.md
```

**设计要点**:
- **滚动 3 天窗口**:只看最新,过期 drop(避免污染时间锚)
- **不锚定目标发布日**:这是**原料**,不是稿子;写稿日由用户/周四 cron 决定
- **7 天去重窗口**:不与近 7 天的每日文件重复
- **每天 1 个文件**:保留历史,方便回看"那天有什么新东西"

---

### 2.1 Job 1：~~资料收集（每周一 07:00）~~ **已删除(v2)**

~~**触发时间**:`0 7 * * 1`(每周一 07:00)~~

**删除原因**:
- v2 的"每日素材"已经把周一的"周总集"功能完全覆盖
- 每天抓一次 + 7 天去重 = 等于一个**流动的 7 天窗口**,比周一固定 1 次更精准
- 用户原话(2026-06-22):「我希望,定期任务,主要是先开展搜集素材的工作,每天跑一次」

**替代关系**:
- ~~`powerbiz-collect-monday` (538d820775a5)~~ — 已删除
- ✅ `powerbiz-daily-collect` (0a76bac3e764) — 每天 07:00

**v1 原文保留**(完整内容见 git history,或备份文件 `05_cron配置.v1.bak`):

**做什么**：
- 抓 12 个资料源（[[01_资料源清单]]）
- 去重 + 入向量库
- 输出"本周候选资料简报"

**可直接复制的命令**：

```bash
hermes cron create "0 7 * * 1" \
  --name "powerbiz-collect-monday" \
  --deliver local \
  --skill web,file \
  --workdir "~/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent" \
  "
你是【电力营商环境 Agent 系统】的「收集员」。

【任务】按以下步骤执行：

1. 读取 /Users/xsx/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent/01_资料源清单.md
   - 找到 12 个核心资料源
   - 优先抓 ✅【实时】标记的 6 个国家级资料源

2. 抓取本周（最近 7 天）以下信息：
   - 政策文件（发改委/能源局/国务院）
   - 行业新闻（中电联/能源新闻网/北极星）
   - 省网公司落地案例（南方电网/国家电网/各省网）
   - 微信公众号爆款（搜狗微信）

3. 抓取完成后做：
   - 去重（与历史资料对比，剔除 30 天内已抓过的）
   - 元数据标记（日期/来源/类型/关键词）
   - 分类（政策类/案例类/数据类）

4. 输出 markdown 报告到：
   /Users/xsx/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent/raw/$(date +%Y%m%d)_本周资料.md

报告必须包含：
- 抓取时间
- 资料源 URL
- 一句话摘要
- 分类标签
- 与历史资料的关联（如果相关）
- 推荐重点（1-3 条最值得关注）

【绝对禁止】
- 不抓内网/不可公开访问的源
- 不写假数据
- 不超过 5000 字（避免 prompt 过长）

【失败处理】
- 抓取失败 → 在报告里记录失败原因
- 全部失败 → 推送到用户手机 + 报警
"
```

**输出位置**：
```
~/maseco-notes/.../AI-Agent/电力营商环境Agent/raw/20260622_本周资料.md
```

### 2.2 Job 2：分析 + 写作（每周四 07:00）

**触发时间**：`0 7 * * 4`（每周四 07:00）

**做什么**：
- 读取本周资料简报
- 跑"分析 Agent"（Planning 模式）→ 输出"结构化分析简报"
- 跑"公众号写作 Agent"（Reflection × 2 轮）→ 输出公众号草稿
- 跑"小红书写作 Agent"（Reflection × 2 轮）→ 输出小红书草稿
- 跑"评估 Agent"（LLM-as-Judge）→ 打分

**可直接复制的命令**：

```bash
hermes cron create "0 7 * * 4" \
  --name "powerbiz-write-thursday" \
  --deliver local \
  --skill file \
  --workdir "~/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent" \
  "
你是【电力营商环境 Agent 系统】的「分析+写作流水线」。

【任务】按以下 4 步严格顺序执行：

═══════════════════════════════════════
Step 1: 读取本周资料
═══════════════════════════════════════
读取 /Users/xsx/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent/raw/ 下最新的「本周资料.md」文件

═══════════════════════════════════════
Step 2: 分析 Agent（Planning 模式）
═══════════════════════════════════════
- 把本周资料按 3 类分类：政策/案例/数据
- 提取每条的 5W1H
- 找出 1-2 个「本周最有信号意义」的主题
- 输出 JSON 格式的结构化分析简报

═══════════════════════════════════════
Step 3a: 公众号写作 Agent（Reflection × 2）
═══════════════════════════════════════
读取 02_公众号写作模板.md 作为模板

两轮 Reflection：
  Round 1（内容质量）：问自己「事实是否准确？数据是否引用？逻辑是否通顺？」
  Round 2（风格调性）：问自己「这像不像电网在职老兵的视角？」

输出 2000-3000 字公众号草稿
保存到：drafts/gzh/$(date +%Y%m%d)_公众号.md

═══════════════════════════════════════
Step 3b: 小红书写作 Agent（Reflection × 2）
═══════════════════════════════════════
读取 03_小红书写作模板.md 作为模板

两轮 Reflection：
  Round 1（钩子强度）：开头 3 句能否钩住人？
  Round 2（互动引导）：是否有合规的互动引导？

输出 300-500 字小红书草稿
保存到：drafts/xhs/$(date +%Y%m%d)_小红书.md

═══════════════════════════════════════
Step 4: 评估 Agent（Evals - 强制）
═══════════════════════════════════════
读取 04_评估体系.md

对公众号草稿用 LLM 评分 prompt 打分（6 维度 100 分制）
对小红书草稿用 LLM 评分 prompt 打分

< 75 分？→ 自动重写（最多 2 轮）
≥ 75 分？→ 标记为「待发布」
≥ 90 分？→ 标记为「标杆样本」，下次作为 few-shot

保存到：drafts/$(date +%Y%m%d)_评估报告.md

═══════════════════════════════════════
【绝对禁止】
═══════════════════════════════════════
- 不写假数据
- 不泄密（不点名单位/不发内部截图）
- 不超过 3500 字（公众号）+ 800 字（小红书）
- 评估 < 75 分的草稿必须重写

═══════════════════════════════════════
【失败处理】
═══════════════════════════════════════
- LLM 调用失败 → 重试 1 次，仍失败则记录 + 跳过
- 草稿生成失败 → 报警到用户手机
- 评估失败 → 草稿标记「待人工评估」

【输出】
最终输出 markdown 报告，包含：
- 1 篇公众号草稿（含评估分数）
- 1 篇小红书草稿（含评估分数）
- 评估报告
"
```

**输出位置**：
```
~/maseco-notes/.../AI-Agent/电力营商环境Agent/drafts/gzh/20260625_公众号.md
~/maseco-notes/.../AI-Agent/电力营商环境Agent/drafts/xhs/20260625_小红书.md
~/maseco-notes/.../AI-Agent/电力营商环境Agent/drafts/20260625_评估报告.md
```

### 2.3 Job 3：发布（每周五 09:00，**人确认后**）

**触发时间**：`0 9 * * 5`（每周五 09:00）

**做什么**：
- 推送本周 2 份草稿到用户手机
- 用户 review 30 分钟
- 人工确认后调用发布 API

**关键设计**：这一步**必须 Human-in-the-loop**——Agent 不能直接发布。

**可直接复制的命令**：

```bash
hermes cron create "0 9 * * 5" \
  --name "powerbiz-publish-friday" \
  --deliver local \
  --skill file \
  --workdir "~/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent" \
  "
你是【电力营商环境 Agent 系统】的「发布助理」。

【任务】为本周的草稿做准备发布工作（不直接发布）：

1. 读取本周所有 drafts/gzh/ 和 drafts/xhs/ 下的草稿
2. 生成「发布清单」到 /Users/xsx/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent/publish/$(date +%Y%m%d)_待发布清单.md
3. 清单包含：
   - 文章标题
   - 评估分数
   - 推荐发布时间（公众号：周三 20:30 / 小红书：周五 19:00）
   - 配图建议位置
   - 标签（公众号：摘要 / 小红书：10 个 tag）
4. 推送到用户：列出「请人工 review 并确认」

【绝对禁止】
- 不直接调用发布 API（必须人工）
- 不修改草稿内容（只整理清单）
- 不发到任何平台
"
```

**输出位置**：
```
~/maseco-notes/.../AI-Agent/电力营商环境Agent/publish/20260626_待发布清单.md
```

**人工确认后**（手工操作）：

```bash
# 把草稿复制到公众号草稿箱（在微信公众平台后台粘贴）
# 把小红书笔记复制到小红书 App（注意：⚠️ 不建议用第三方自动发布工具，封号风险极高）

# 30 分钟后回看发布状态
hermes cron run powerbiz-publish-friday
```

---

## 二点五、已创建的实际 job（2026-06-21 验证通过）

下面 3 个 job 已经实跑创建成功，可在 `hermes cron list` 中看到：

| Job ID | Name | Schedule | Next Run | Skills |
|---|---|---|---|---|
| `538d820775a5` | powerbiz-collect-monday | `0 7 * * 1` | 2026-06-22 07:00 | web, file |
| `8beeb9f3bfcb` | powerbiz-write-thursday | `0 7 * * 4` | 2026-06-25 07:00 | file |
| `0ea012bee819` | powerbiz-publish-friday | `0 9 * * 5` | 2026-06-26 09:00 | file |

**重要**：
- 完整 prompt 落在 `~/.hermes/scripts/powerbiz_*.sh`（3 个脚本），cron job 通过 `--script` 注入。
- 每个 job 都有独立 workdir，自动加载项目 AGENTS.md / Obsidian 上下文。
- 第 1 次运行前建议手工跑一次：`hermes cron run powerbiz-collect-monday`，校准 prompt。

---

## 三、辅助 cron jobs

### 3.1 每日健康检查（每天 22:00）

```bash
hermes cron create "0 22 * * *" \
  --name "powerbiz-healthcheck-daily" \
  --deliver local \
  --no-agent \
  --script ~/.hermes/scripts/powerbiz_healthcheck.sh
```

**脚本内容**（先建好）：

```bash
#!/bin/bash
# ~/.hermes/scripts/powerbiz_healthcheck.sh
# 每日健康检查

VAULT_DIR="/Users/xsx/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent"

# 1. 检查 raw/ 目录（最近 7 天有文件？）
LATEST_RAW=$(ls -t "$VAULT_DIR/raw/" 2>/dev/null | head -1)
if [ -z "$LATEST_RAW" ]; then
  echo "⚠️ 警告：raw/ 目录为空"
fi

# 2. 检查 drafts/ 目录（待发布草稿数量）
DRAFT_COUNT=$(find "$VAULT_DIR/drafts/" -name "*.md" 2>/dev/null | wc -l)
echo "📊 当前待发布草稿：$DRAFT_COUNT 篇"

# 3. 检查向量库（如果存在）
if [ -d "$VAULT_DIR/.chromadb" ]; then
  echo "✅ 向量库存在"
else
  echo "⚠️ 向量库不存在"
fi

# 4. 输出
echo "=== Health Check $(date +%Y-%m-%d) ==="
echo "Latest raw: $LATEST_RAW"
echo "Drafts count: $DRAFT_COUNT"
```

### 3.2 每月复盘（每月最后一天 22:00）

```bash
hermes cron create "0 22 L * *" \
  --name "powerbiz-monthly-review" \
  --deliver local \
  --skill file \
  --workdir "~/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent" \
  "
你是【电力营商环境 Agent 系统】的「月度复盘员」。

【任务】生成本月复盘报告：

1. 统计本月：
   - 收集的资料条数
   - 产出的草稿篇数
   - 评估分数分布（多少 ≥ 90，多少 75-89，多少 < 75）
   - 实际发布的篇数

2. 找出 3 篇本月最优秀的草稿（评估 ≥ 90）
   - 提取其写作特征
   - 作为下月的「标杆样本」

3. 找出 3 个常见问题（评估 < 75 的）
   - 给出 prompt 改进建议

4. 报告输出到：reviews/$(date +%Y%m)_月度复盘.md

【输出格式】
- 本月数据汇总
- 标杆样本（3 篇）
- 常见问题（3 个）
- 下月 prompt 改进建议
- 跑通标准是否达成（公众号 500 粉 / 单篇 1000+ 阅读）
"
```

---

## 四、cron 生命周期管理

### 4.1 创建后查看

```bash
# 查看所有 cron job
hermes cron list

# 查看特定 job
hermes cron list | grep powerbiz
```

### 4.2 暂停 / 恢复

```bash
# 暂停某个 job（比如休假时）
hermes cron pause powerbiz-write-thursday

# 恢复
hermes cron resume powerbiz-write-thursday
```

### 4.3 立即触发（不等到定时）

```bash
# 立即跑一次（不等 cron 时间）
hermes cron run powerbiz-collect-monday
```

### 4.4 编辑 / 删除

```bash
# 编辑（修改 schedule 或 prompt）
hermes cron edit powerbiz-collect-monday

# 删除
hermes cron remove powerbiz-collect-monday
```

---

## 五、哪些 prompt 写进 cron？哪些由人触发？

| Prompt 类型 | 进 cron 吗？ | 理由 |
|---|---|---|
| 资料收集 | ✅ 进 | 机械化、不需要人决策 |
| 分析 + 写作 | ✅ 进 | 评估< 75 自动重写，不需要人 |
| 评估 | ✅ 进（嵌入写作 job 里） | 自动化核心环节 |
| 发布 | ❌ 不进 | **必须人工 review**（保命环节） |
| 选题决策 | ❌ 不进 | 靠人（涉及敏感度判断） |
| 紧急删稿 | ❌ 不进 | 靠人（涉及风险判断） |
| prompt 调整 | ❌ 不进 | 靠人（Agent 自己调 prompt 是危险） |

---

## 六、第一次跑通的实操步骤

### 6.1 准备

```bash
# 1. 创建目录
mkdir -p ~/maseco-notes/maseco-notes/04_副业（公众号、AI 部署复盘）/AI-Agent/电力营商环境Agent/{raw,drafts/gzh,drafts/xhs,publish,reviews,.chromadb}

# 2. 创建健康检查脚本
mkdir -p ~/.hermes/scripts
# (复制上面的 powerbiz_healthcheck.sh)

# 3. 启用 web 工具
hermes tools enable web
```

### 6.2 第一次：手工跑一次（不靠 cron）

```bash
hermes chat -q "
读取 ~/maseco-notes/.../电力营商环境Agent/00_总体方案.md
按 4 步工作流完整跑一次：
1. 收集 12 个资料源
2. 分析 + 写作（公众号 + 小红书）
3. 评估打分
4. 准备发布清单（不直接发布）
"
```

### 6.3 校准 prompt

观察 LLM 输出：
- 公众号草稿 ≥ 75 分？→ prompt 可以
- 公众号草稿 < 75 分？→ 修改 prompt，重跑
- 重复校准 3-5 次后，prompt 稳定 → 上 cron

### 6.4 上 cron

复制上面的 3 个命令，逐个执行。

### 6.5 跑 1 周看稳定性

- 周一：看 raw/ 资料是否正常抓
- 周四：看 drafts/ 草稿质量
- 周五：人工 review 后发布

---

## 七、常见问题

### Q1：cron job 跑失败了怎么办？

```bash
# 查看 job 状态
hermes cron status

# 查看日志
hermes logs cron --since 1d | grep powerbiz

# 立即重跑
hermes cron run <job-name>
```

### Q2：LLM API 限流了怎么办？

在 prompt 里加重试逻辑：
```
【重试策略】
- 第一次失败 → 等 30s 重试
- 第二次失败 → 等 60s 重试
- 第三次失败 → 报警 + 跳过
```

### Q3：草稿质量一直不达标？

- 评估分数连续 2 周 < 75 → 暂停 cron
- 手工 review 5 篇不达标草稿
- 找出共性问题（是不是 prompt 错了？资料源变了？）
- 调整 prompt 或更换 LLM 模型
- 重新跑通后再启用 cron

### Q4：资料源失效了怎么办？

- 每月 1 次手工检查 12 个资料源 URL
- 失效的源在 [[01_资料源清单]] 中标红
- 添加新源

### Q5：评估分数虚高怎么办？

- LLM 评估可能"放水"
- 每月 1 次人工抽检 5 篇，对比 LLM 评分
- 偏差 > 10 分 → 重新校准评估 prompt

---

## 八、参考

- 📚 hermes cron 官方文档：https://hermes-agent.nousresearch.com/docs/user-guide/features/cron
- 📚 [[00_总体方案]]（4 步工作流）
- 📚 [[01_资料源清单]]（12 个资料源）
- 📚 [[04_评估体系]]（评估 prompt）

---

**维护者**：xsx | **最后更新**：2026-06-21 | **版本**：v1.0

> 下一份文档：[[06_风险与合规]] — 11 条红线 + 4 类风险
