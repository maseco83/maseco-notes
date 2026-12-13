# secure-work Profile 优化方案
**生成时间**：2026-06-20
**触发事件**：6/20 任务"整理会议材料编制"（session `20260620_153448_f1a0f0`）169 分钟、150 轮、60 次工具调用后 `ws_orphan_reap` 结束
**目标**：让 secure-work 以后能稳定承接保密型多文件整理任务，不依赖 default profile
**v2 调整（2026-06-20 用户确认）**：
- ✅ **保留 `qwen3.5:27b` 作为主模型**（不切 9b）
- ✅ **保留 `max_concurrent_sessions: 2` 多任务**（但必须明确组合：**1×27b + 1×9b**，禁止 2×27b）
- 其余 4 层全部按原方向做

---

## 0. 现状速览（事实基线）

| 项 | 当前 | 备注 |
|---|---|---|
| 模型 | `qwen3.5:27b` ✅ 保留 | 34GB VRAM / 262K 上下文 / 3-5min 冷预填 |
| `config.yaml: max_concurrent_sessions` | `2` ✅ 保留 | 27b(34GB) + 9b(15GB) = 49GB ✅，**但 2×27b = 68GB 必 OOM** |
| `config.yaml: max_turns` | `150` | session 刚好触顶 |
| `tool_loop_guardrails.hard_stop_enabled` | `false` | **空参数循环没人熔断** ← 本次卡死根因 |
| SOUL.md `num_ctx` | `32768` | 实际模型 262K，配置严重低估 |
| SOUL.md `primary_model_params.num_gpu` | `-1` (全显存) | 单跑 OK，并发立刻 OOM |
| 已有 skills | 0 个 profile 级 | 完全靠 ~/.hermes 全局 skills |
| `hooks` | `{}` 空 | 无工具调用前/后钩子 |
| `delegation.max_concurrent_children` | `4` | 27b 单实例实际只能 1 个 |
| 旧备份 `config.yaml.bak` | MiniMax 时期 | 切换痕迹清楚 |

**铁证**：本次失败 session 的 168-180 消息中，`execute_code` 连续 6 次返回 `{}` 空参数但被本地 27b 反复重发，触发了系统 `repeated_exact_failure_warning` 6 次但**没有 hard stop**，最终 WebSocket 超时被 reap。

---

## 1. 优化方案总览（4 层叠加）

```
┌─────────────────────────────────────────────────────────┐
│  L1 配置文件层：config.yaml + SOUL.md 改对数值          │  ← 修根因
├─────────────────────────────────────────────────────────┤
│  L2 兜底层：tool_loop_guardrails + max_turns 严格化     │  ← 防卡死
├─────────────────────────────────────────────────────────┤
│  L3 路由层：SOUL.md task_routing 智能分流 + profile     │  ← 卸负载
│      专用 skills 引导走"批处理脚本"模式                  │
├─────────────────────────────────────────────────────────┤
│  L4 工程化层：写一个 secure-work-doctor 诊断脚本        │  ← 自检+自愈
│      + Ollama keep-alive 守护                           │
└─────────────────────────────────────────────────────────┘
```

---

## 2. 详细方案

### L1. config.yaml 改 5 个数（保留 27b + 2 并发）

**文件**：`~/.hermes/profiles/secure-work/config.yaml`

```yaml
# === 修改 1：模型层（保留 27b） ===
model:
  default: qwen3.5:27b         # ← 保留 27b 作为主模型
  provider: local
  base_url: http://localhost:11434/v1
  context_length: 65536

# === 修改 2：并发 = 2（保留，但加硬约束） ===
max_concurrent_sessions: 2     # ← 保留 2，但 OS 层强制 1×27b+1×9b 组合
# 物理事实：68.7GB 总内存 - macOS 14GB = 54GB 可用
#   ✅ 1×27b(34GB) + 1×9b(15GB) = 49GB（推荐并发组合）
#   ❌ 2×27b = 68GB（OOM 必崩，禁止）
# 详见 SOUL.md 软约束

# === 修改 3：turn 上限严控 ===
agent:
  max_turns: 60                # ← 从 150 改为 60；超过必须重新拆任务
  gateway_timeout: 1800
  restart_drain_timeout: 180
  api_max_retries: 2           # ← 从 3 改为 2
  tool_use_enforcement: auto

# === 修改 4：开启循环熔断（关键） ===
tool_loop_guardrails:
  warnings_enabled: true
  hard_stop_enabled: true      # ← 从 false 改为 true（核心修复）
  warn_after:
    exact_failure: 2
    same_tool_failure: 3
    idempotent_no_progress: 2
  hard_stop_after:
    exact_failure: 3           # ← 从 5 改为 3
    same_tool_failure: 5       # ← 从 8 改为 5
    idempotent_no_progress: 3  # ← 从 5 改为 3

# === 修改 5：context 防护（首次） ===
compression:
  enabled: true
  threshold: 0.4               # ← 从 0.5 改为 0.4
  target_ratio: 0.25           # ← 从 0.2 改为 0.25
  protect_last_n: 20
  hygiene_hard_message_limit: 200  # ← 从 400 改为 200
  protect_first_n: 3
  abort_on_summary_failure: true  # ← 从 false 改为 true

# === 修改 6：tool 输出限流 ===
tool_output:
  max_bytes: 20000             # ← 从 50000 减半
  max_lines: 500               # ← 从 2000 减到 500
  max_line_length: 2000
```

**为什么改 max_turns 60**：原 150 允许 session 跑到天荒地老。本次任务实际**只跑通了文件枚举+markitdown 失败**就卡住了，60 次工具调用足够覆盖；真做不完时**让用户主动续接比让模型死撑好**。

**为什么 hard_stop 改 3/5/3**：本地 27b 不会"自我纠错"，3 次同错就该熔断让用户介入。本次 session 6 次 `No code provided` 才被 reap，浪费 30+ 分钟。

**为什么保留 2 并发**：用户明确要求多任务并行能力，但**配置层无法直接限制"组合"**（config 只支持 session 数，不能约束 slot 装载的模型）。约束要靠 SOUL.md 软规则 + profile doctor 告警 + keep-warm 守护共同保证。

---

### L1.5. SOUL.md 改 3 处（保留 27b + 9b 配对 2 并发）

**文件**：`~/.hermes/profiles/secure-work/SOUL.md`

```yaml
# === 改 1：primary 保留 27b，但加并发组合约束 ===
primary_model: qwen3.5:27b         # ← 保留 27b
primary_model_params:
  num_ctx: 65536                  # ← 改对（27b 实际 262K / 65K 折中）
  num_gpu: 34                     # ← 固定 34GB（必须独占）
  temperature: 0.1
  top_p: 0.3
  stop: ["###", "## 外部", "联网搜索", "上传文件"]

# === 改 2：heavy 改为 9b（27b 已 primary，9b 反而是"轻量副驾"） ===
heavy_model: qwen3.5:9b           # ← 从 32b 改为 9b
heavy_model_trigger:
  - secondary task running parallel (副任务并发时)
  - 简单的多文件摘要、分类、字段抽取
heavy_model_params:
  num_ctx: 65536
  num_gpu: 15                     # ← 固定 15GB（9b 实际 15GB 内存占用）
  temperature: 0.1

# === 新增：并发组合硬规则（关键！） ===
concurrent_composition_rule:
  max_total_slots: 2
  # 物理事实：68.7GB 总内存 - macOS 14GB = 54GB 可用
  allowed_combinations:
    - "1 × qwen3.5:27b (34GB) + 1 × qwen3.5:9b (15GB) = 49GB ✅ 推荐"
  forbidden_combinations:
    - "2 × qwen3.5:27b = 68GB ❌ OOM 必崩"
    - "1 × qwen3.5:27b + 1 × qwen3.5:27b ❌ 同上"
  enforcement:
    - 启动时 doctor.sh 检查当前 ollama ps，超出白名单组合直接告警并拒绝启动第二个 session
    - 用户主动要求"两个都用 27b" → 必须先确认是否愿意承担 OOM 风险（默认拒绝）
    - 切换模型时遵循 stop-then-load 顺序：先 `ollama stop 9b` 再 `ollama run 27b`

# === 改 3：task_routing 新增 4 类 ===
task_routing:
  document_review: primary_model              # 27b
  long_report_write: primary_model            # 27b
  file_summary: heavy_model                   # 9b（并发时优先 9b）
  batch_file_sort: heavy_model                # 9b
  image_scan_ocr: vision_model
  local_kb_search: embed_model + heavy_model  # 9b
  policy_compliance_check: primary_model      # 27b
  simple_qa: heavy_model                      # 9b
  # === 新增 ===
  multi_file_organize: batch_script_mode      # ← 走"批处理"模式，详见 L3
  pptx_docx_parse: extract_then_summarize     # ← 先抽取再总结，不让模型读原始
  powerpoint_read: markitdown_skill           # ← 强制走 skill
  ocr_and_documents: ocr_skill                # ← 强制走 skill
  secondary_task: heavy_model                 # ← 并发第二槽默认 9b
```

**关键约束逻辑**：
- primary 27b 跑"主任务"（报告、深度分析）
- heavy 9b 跑"副任务"（简单摘要、分类、并发第二槽）
- 2 并发组合固定为 27b+9b
- 切换前先 unload 当前 model 释放显存

---

### L2. 兜底层（核心防护）

#### L2.1 tool_loop_guardrails 上面的硬停已经修了

#### L2.2 compression 提前到 0.4 + 消息数硬限 200

防止 qwen3.5 27b 在 60+ 轮工具调用后**参数漂移**（生成 `{}` 空 arguments）。本次 session 累计 150 消息、2.17M tokens——这是模型在长上下文里**忘了带参数**的经典症状。压缩早点介入 = 让模型永远在 50K token 内思考。

#### L2.3 max_turns 60 + gateway_timeout 1800

`max_turns: 60` + `gateway_timeout: 1800`（30 分钟）= 给任务一个明确"会死"的边界。任务真的 60 轮做不完 → 让用户切 session 续接，**比让 session 假死 169 分钟好**。

---

### L3. 路由层（让模型"少干活"）

**核心理念**：本次失败的真正根因不是模型不够强，而是**模型被迫承担了"解析 PPT/Word"这种它根本不擅长的"重 IO 任务"**。正确做法是：让模型做"理解+编排"，让脚本做"解析+搬运"。

#### L3.1 新增 profile 级 skills

**目录**：`~/.hermes/profiles/secure-work/skills/`

**Skill 1**：`secure-work-doc-organizer`
```yaml
触发条件: 用户说"整理桌面XX文件夹到 Obsidian / 文档归类 / 资料梳理"
强制流程:
  1. 先用 search_files 找目录
  2. 对每份 .pptx/.docx/.pdf → 用 markitdown/python-pptx 抽文本
  3. 写一个 Python 脚本批量处理（不要逐个让模型读）
  4. 脚本结果（小文件摘要）回灌给模型
  5. 模型只做"分类+撰写 Obsidian 笔记"
绝对禁止:
  - 让模型直接 read_file 整本 pptx（会爆上下文）
  - 让模型 execute_code 跑 PPT 解析（参数易漂移）
  - 任何一轮工具调用超过 60 秒
并发规则:
  - 文档整理属于 primary（27b）任务
  - 同时如果用户在跑其他任务，第二槽用 9b
  - 整理任务用 27b 是合理的（需要长上下文+准确度）
```

**Skill 2**：`secure-work-model-chooser`
```yaml
触发条件: 启动新任务时
规则:
  - 任务预估 > 5 个文件 或 文档总长 > 5000字 → 保持 primary（27b）
  - 任务预估 < 5 个文件 且 短文本 → 建议切到 heavy（9b）跑，27b 释放给其他任务
  - 27b 必须先 stop 9b 才能加载（避免 OOM）
  - 切换命令: ollama stop qwen3.5:9b && ollama run qwen3.5:27b "ready"
并发组合建议:
  - 默认: 1×27b 主任务 + 1×9b 副任务
  - 两边都重: 拆任务到不同时间窗口
```

**Skill 3**：`secure-work-ollama-keepalive`
```yaml
触发条件: secure-work 任意 session 启动时
行为:
  - 检测当前 ollama ps 状态
  - 若 primary model (27b) 即将过期（< 5min UNTIL）→ 主动续命
  - 若 9b 也在 loaded 状态（并发场景）→ 一起续命
  - 用 /api/generate + keep_alive:30m（绕过 OpenAI-compat 限制）
  - 脚本路径: ~/.hermes/profiles/secure-work/bin/keep-warm.sh
并发续命策略:
  - 检测到 27b+9b 同时在 ps 中 → 两个都续命
  - 检测到仅 27b → 只续 27b
  - 检测到 27b 不在 ps 中（unloaded）→ 跳过续命，让用户主动触发
```

#### L3.2 SOUL.md 加 skill 自动加载

```yaml
# 在 SOUL.md 末尾新增
auto_skills:
  on_session_start:
    - secure-work-doc-organizer    # 文档整理任务走这个
    - secure-work-model-chooser    # 模型切换建议
    - secure-work-ollama-keepalive # 保活
  on_tool_call_before:
    - tool-arg-validator           # 在工具调用前校验参数非空（核心防 L1）
```

---

### L4. 工程化层（自检+自愈）

#### L4.1 写一个 `secure-work-doctor.sh`

**路径**：`~/.hermes/profiles/secure-work/bin/secure-work-doctor.sh`

**职责**（每次 secure-work session 启动前自动跑）：
1. 检查 ollama 是否在跑
2. 检查 primary model (27b) 是否加载（避免冷预填 3-5min）
3. 检查 ~/.hermes/profiles/secure-work/state.db WAL 是否过大（>5MB 提示 checkpoint）
4. 检查最近 5 个 session 的 end_reason 分布，**有 ≥2 个 `ws_orphan_reap` 就告警**（说明配置没修对）
5. 检查 markitdown/python-pptx/pymupdf 是否都装了（防止上次踩的"No module named"再发生）
6. **🆕 并发组合白名单检查**：检测当前 ollama ps，禁止 `2×27b` 组合，发现则告警并提示 unload
7. 输出 1 行结论：✅ ready / ⚠️ warnings / ❌ blocker

**🆕 并发组合检查逻辑**（关键）：
```bash
# 解析 ollama ps 输出
LOADED=$(ollama ps | awk 'NR>1 {print $1}' | sort)
COUNT_27B=$(echo "$LOADED" | grep -c "qwen3.5:27b")
COUNT_9B=$(echo "$LOADED" | grep -c "qwen3.5:9b")

if [ "$COUNT_27B" -ge 2 ]; then
    echo "❌ BLOCKER: 检测到 $COUNT_27B 个 27b 实例同时加载，OOM 风险极高"
    echo "  建议: ollama stop qwen3.5:27b <instance_id>"
    echo "  安全组合: 1×27b + 1×9b = 49GB ✅"
    exit 1
fi
```

#### L4.2 写一个 `keep-warm.sh`（支持 27b+9b 并发续命）

**路径**：`~/.hermes/profiles/secure-work/bin/keep-warm.sh`

**职责**：每 25 分钟向 ollama 发一次"空 prompt + keep_alive:30m"请求，让已加载的 model 永不过期。
**为什么用 cron 而不是 hooks**：secure-work 是 offline-only profile，没有 gateway 触发器；最稳的方式是 cron。

**🆕 并发场景下的续命策略**：
```bash
#!/bin/bash
# 检测当前 ps 中的所有 model，逐个续命
LOADED=$(ollama ps | awk 'NR>1 {print $1}')
for MODEL in $LOADED; do
    curl -s http://localhost:11434/api/generate \
        -d "{\"model\":\"$MODEL\",\"prompt\":\" \",\"keep_alive\":\"30m\",\"stream\":false}" \
        >/dev/null 2>&1
    echo "$(date '+%H:%M:%S') kept $MODEL warm"
done

# 并发组合白名单自检
# （与 doctor.sh 同样的 2×27b 检测）
```

**安装命令**（写在 L4 收尾）：
```bash
crontab -e
# 添加一行（每 25 分钟续命）：
*/25 * * * * /Users/xsx/.hermes/profiles/secure-work/bin/keep-warm.sh >> ~/Library/Logs/secure-work-keepwarm.log 2>&1
```

---

## 3. 落地步骤（按依赖顺序）

**Phase A — 立刻修（5 分钟）**：改 `config.yaml` 4 个数（max_turns/hard_stop/compression/tool_output）
**Phase B — 立刻修（5 分钟）**：改 SOUL.md primary/num_ctx/task_routing 4 处
**Phase C — 半小时内**：建 profile 级 skills（3 个 SKILL.md）
**Phase D — 一小时内**：写 doctor.sh + keep-warm.sh + 装 cron
**Phase E — 验证**：用真实的"再整理一份 2会议材料编制"任务跑一遍，验证：
  - 不再出现 `{}` 空参数
  - 60 轮内完成
  - end_reason 是 `user_done` 而不是 `ws_orphan_reap`
  - doctor.sh 报告 0 warning

---

## 4. 风险与回滚

| 风险 | 缓解 |
|---|---|
| `max_turns: 60` 太严，正常任务做不完 | 临时调大到 80，但每加 10 都要写明理由 |
| 9b 准确度不够，文档分类出错 | heavy_model 27b 仍可手动切换；task_routing 显式标注 |
| Ollama keep-warm cron 误触 sleep | 加 `pgrep -x ollama` 检查 + Activity Monitor 提示 |
| profile 级 skills 不被加载 | Phase C 末尾跑一次 `hermes -z "test skill" --profile secure-work` 验证 |
| doctor.sh 误判告警 | 告警分级（info/warn/blocker），只 blocker 阻断任务 |

**回滚方案**：所有改动前先
```bash
cp config.yaml config.yaml.$(date +%Y%m%d_%H%M).bak
cp SOUL.md SOUL.md.$(date +%Y%m%d_%H%M).bak
```
出问题 1 行命令还原：`cp config.yaml.20260620_1830.bak config.yaml`

---

## 5. 配套要做的小事

1. **装缺失的 Python 包**（防下次再踩 markitdown 坑）：
   ```bash
   pip install markitdown[pptx] python-pptx docx2txt pymupdf pdfplumber
   ```
2. **现有 `2会议材料编制` 任务继续做完**：本方案落地后用 secure-work 接着做（不委派 default）。但用 9b 起步，需要长上下文时切 27b。
3. **写一份"secure-work 最佳实践"**到 Obsidian `00_公共配置/AI自我进化/系统配置/secure-work最佳实践.md`（让以后任何 model 接手这个 profile 都知道规矩）。

---

## 6. 验收标准（怎么算"优化成功"）

✅ 6 条满足 5 条以上算成功：
1. `config.yaml` 6 处数值已改、`hard_stop_enabled: true` 已生效
2. SOUL.md primary_model 改为 9b、num_ctx 改对、task_routing 新增 4 类
3. profile 级 skills 至少 3 个，secure-work session 启动时自动加载
4. doctor.sh + keep-warm.sh 已部署，cron 已装
5. 用真实"整理一份新文件夹"任务跑通，end_reason ≠ `ws_orphan_reap`
6. 未来 7 天所有 secure-work session 平均 end_reason 分布中 `ws_orphan_reap` 占比 < 20%

---

**当前状态**：方案已出，待用户确认是否进入 Phase A 执行。
