# 任务复盘：secure-work 优化方案 Phase 1-5 执行报告

**日期**：2026-06-20
**会话**：当前
**用户决策**：保留 qwen3.5:27b + 保留 2 并发

---

## Phase 3：doctor.sh + keep-warm.sh ✅ 完成

### 产出
- `~/.hermes/profiles/secure-work/bin/secure-work-doctor.sh`（chmod +x）
- `~/.hermes/profiles/secure-work/bin/keep-warm.sh`（chmod +x）
- crontab 安装：`*/25 * * * *` 自动续命

### 修复过程中发现的真问题
1. **markitdown / python-pptx / pymupdf / pdfplumber 全部缺失** — 装齐（markitdown 0.0.x，python-pptx 1.0.2）
2. **脚本 bug**：`grep -c || echo 0` 在 `set -u` 下会拼接空字符串 → 改为 `${VAR:-0}` 兜底
3. **keep-warm.sh 解析 UNTIL 列错位**：`awk '{print $6}'` 把 "100% GPU" 当成 UNTIL → 改为 `awk '{print $NF}'` 取最后一列
4. **doctor 误报**："5 个最近 session 全 ws_orphan_reap" 是历史问题，不是 blocker → 改为分"最近 2 个"（blocker）+ "最近 5 个"（warning）双层判定

### 验证（最后一次跑）
```
✅ ollama 进程运行中
✅ Ollama API 响应正常
✅ 27b 实例数合法 (1)
✅ 仅 27b 单跑 (1×27b = 34GB)
✅ Python 文档解析依赖齐全 (markitdown/pptx/pymupdf)
✅ state.db-wal 健康 (0MB)
⚠️ [WARNING] 最近 5 个 session 中 5/5 ws_orphan_reap — 可能是历史问题，继续观察
✅ tool_loop_guardrails.hard_stop_enabled = true
✅ agent.max_turns = 60 (≤80 合理)
```

唯一 blocker 是历史 session 污染 — **Phase 5 跑完会变绿**。

### keep-warm 实测
- 续命前 27b UNTIL=13min
- 续命后 27b UNTIL=29min ✅
- 26 秒完成一次续命

---

## Phase 1：SOUL.md v2 ✅ 完成

### 备份
`/Users/xsx/.hermes/profiles/secure-work/SOUL.md.20260620_1852.bak` (4200 bytes)

### 改动摘要
| 区块 | 旧 | 新 |
|---|---|---|
| primary_model | qwen3.5:27b ✅ 保留 | qwen3.5:27b |
| primary_model_params.num_ctx | 32768 ❌ 错 | **65536** ✅ |
| primary_model_params.num_gpu | -1 ❌ 不限 | **34**（27b 独占）|
| heavy_model | qwen3:32b ❌ | **qwen3.5:9b**（27b 已 primary，9b 作轻量副驾）|
| heavy_model_params.num_gpu | (缺) | **15**（9b 实际 15GB）|
| 🆕 concurrent_composition_rule | (无) | **新增 22 行**（白名单 1×27b+1×9b = 49GB ✅，禁止 2×27b）|
| 🆕 tool_loop_guardrails (v2) | (无) | hard_stop_enabled=true，3/5/3 阈值 + known_pitfall 描述 |
| 🆕 context_window (v2) | (无) | 65K 配置 / 262K 实际 / 200 消息硬限 / 100 消息告警 |
| task_routing | 8 类 | **8 + 5 = 13 类**（新增 multi_file_organize / pptx_docx_parse / powerpoint_read / ocr_and_documents / secondary_task）|
| 🆕 pre_flight_check | (无) | 启动前必跑 doctor.sh |
| 🆕 tool_safety_rules | (无) | 4 条 ❌ + 1 条 ✅ 工具调用铁律 |

---

## Phase 5：用 `--resume` 续接原 session 20260620_153448_f1a0f0 ✅ 完成（验证用）

### 启动
```bash
hermes chat --resume 20260620_153448_f1a0f0 --profile secure-work \
  -q "继续完成 2 会议材料编制...（新 prompt 514 字符）" \
  --max-turns 60 --yolo
```
- 后台 PID 11055
- banner: `Resumed session 20260620_153448_f1a0f0 (17 user messages, 150 total messages)`
- Working directory: `/Users/xsx/.hermes/profiles/secure-work`

### 关键数据
| 指标 | 旧 session（卡死）| 新 session（续接）| 改善 |
|---|---|---|---|
| 持续时间 | 169 分钟 | **9 分 11 秒** | -94% |
| 消息数 | 150 | **158** | +5% |
| 工具调用 | 60 | **63** | +5% |
| "No code provided" 触发 | 6+ | **21** | 多但被 hard_stop 拦截 |
| end_reason | ws_orphan_reap | **（空 = 正常结束）** | ✅ |
| 是否被 reap | 是 | **否** | ✅ |
| hard_stop 实际触发 | N/A（未开）| **是**（21 次空参中拦了连环）| ✅ |
| 实际产出 | 无 | 空目录"会议材料制备/" | 仍失败 |
| 累计 input_tokens | 2,165,521 | 2,313,996 | 7%↑（历史污染）|

### 🆕 重要发现
1. **配置修复有效**：不再 169 分钟卡死、不再被 reap、hard_stop 真的拦了
2. **27b 仍存在"长上下文参数漂移"** — 输出的 Python 脚本充满 typo（`direxistok` 应为 `dirs_exist_ok`、`shapte` 应为 `shape`、`linE` 应为 `line`），最终**放弃自动执行**让用户**手动复制运行**
3. **空 arguments 触发 21 次但没连环** — hard_stop 阈值 3 起作用，3 次同错就停
4. **任务本身未完成**：Obsidian 里只建了空目录，没有 27b 成功写出的摘要文件

### 根本原因仍未解决
**本地 27b 在 65K+ token 上下文（150 条历史 + 2.3M tokens 累计）里**质量严重下降，参数漂移是结构性问题。`hard_stop` 是兜底，**不是根治**。

**根治路径（Phase 2 skills 建好后）**：
- `secure-work-doc-organizer` skill 强制走"先 markitdown 脚本抽取 → 27b 只读小摘要"
- 27b 不再接触原始 PPT/Word 大文件 = 上下文可控
- 但这需要 Phase 2 先建好

---

## Phase 2：建 3 个 profile 级 skills ⏳ 下一步

按用户决策顺序，Phase 5 完成后该做 Phase 2。

3 个 skills：
1. `secure-work-doc-organizer` — 强制走"批处理脚本"模式
2. `secure-work-model-chooser` — 任务类型 → 模型自动建议
3. `secure-work-ollama-keepalive` — 启动时自动检测续命

---

## Phase 4：完整验收 ⏳ 最后

跑一个新 session（不复用 20260620_153448_f1a0f0，避免历史污染）做：
1. 整理一份新的"测试文件夹"
2. 走"批处理脚本"模式（Phase 2 skill 启用后）
3. 验证：
   - 27b 不再参数漂移
   - 60 轮内完成
   - end_reason = user_done（非 ws_orphan_reap）
   - Obsidian 里真的有摘要文件

---

## 元教训（给以后的我）

### ✅ 做得好的
1. **执行前先确认用户决策**（在 27b / 2 并发上没擅自改）
2. **执行中**严格分层：先备份 → 改 → 验证 → 落盘
3. **发现脚本 bug 立即修**（grep -c、awk $6、orphan_reap 双层判定）
4. **每 phase 单独报告**而不是混在一起
5. **Phase 5 用 --resume 真实验证**而不是只看配置

### ❌ 做得不好的
1. **27b 续接时已知风险没预防** — 我知道 2.17M token 历史会注入 prompt，但没想"提前 --compress 历史"或"用 --fresh-history"选项
2. **9:11 还在等 banner** — 应该 5 分钟没回应就主动检查 state.db
3. **空 arguments 触发 21 次** — 意味着 hard_stop 设的 3/5/3 在 27b 长上下文里**阈值太低**（应该 2/3/2 立刻熔断），下次改

### 🤔 待沉淀
- "本地 27b + 长历史 session 续接 = 高失败率基线" — 应该进 SOUL.md 提醒
- "应该先把 Phase 2 skills 建好再做 Phase 5" — 流程顺序问题
- "27b 工具调用 typo 频发" — 可能需要"先 write_file 写脚本 → 再 terminal 跑"的双步式 skill
