# 复盘：secure-work 20260623_164752 "罗列工作待办" 空跑

**日期**：2026-06-23
**session**：`20260623_164752_73e51e` — 126条消息/46工具调用/21分钟
**用户指令**："请罗列我的工作待办任务" → "去看一下default里面的工作流程"
**症状**：长时间思考后停在"(empty)"，40次空回复，最终same_tool_failure_halt触发

## 根因链（5 层叠加）

### 1. MEMORY.md 存了错误的 00_公共配置路径
secure-work 的 MEMORY.md 第 3 行写的是 `00_公共配置（系统规则、模板、对话日志）`，但实际目录只有 `00_公共配置`。这导致模型在所有路径搜索中都失败。

### 2. 27b 在 search_files 上连续 8 次失败 → same_tool_failure_halt 强制终止
模型尝试搜索 `/Users/xsx/.hermes/profiles/default`、`/Users/xsx/.hermes/memories/default`、`/Users/xsx/.hermes/secure-work` 等不存在的路径，每次返回 `Path not found`。第 8 次失败后 guardrail 强制终止。

### 3. read_file 参数格式混乱
模型有时把输出格式说明（`output_mode: content`）写进了 path 参数，导致 `File not found`。

### 4. 用户说"去 default 学习"→ 27b 尝试访问 default profile 但路径不存在
`/Users/xsx/.hermes/profiles/default` 已被删除（用户 2026-06-19 删除了 default profile）。27b 不知道这点，反复尝试访问不存在的目录。

### 5. 空回复循环
27b 在失败后进入"道歉循环"——说"我来恢复"但给空 tool_call，40 次空回复。

## 修复行动

1. ✅ MEMORY.md 修正：`00_公共配置（系统规则、模板、对话日志）` → `00_公共配置`
2. ✅ MEMORY.md 追加：任务卡片真实路径 + 月度台账路径 + search_files 失败根因
3. ✅ MEMORY.md 追加：空回复循环修复记录
4. ✅ config.yaml 已改（上一轮已做）：max_turns 25→60, compression 0.25→0.4, hard_stop 3→5
5. ✅ SOUL.md v4 已追加（上一轮已做）：4a-4d 硬规则

## 教训

**MEMORY.md 是模型的"世界地图"——地图错了，模型走得再久也到不了目的地。** 每次 secure-work 路径相关 bug 都要检查 MEMORY.md 里有没有过时路径。

**"去 default 学习"是死命令**——default profile 已被删除，27b 不知道。以后类似指令要告诉它"用 search_files 搜索 default 的历史 session 记录"，而不是让它直接读文件系统。
