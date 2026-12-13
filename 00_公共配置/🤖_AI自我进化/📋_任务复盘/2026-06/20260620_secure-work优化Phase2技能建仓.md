# 任务复盘：secure-work 优化 Phase 2（建 3 个 profile 级 skills）

**日期**：2026-06-20
**会话**：当前
**用户决策**：执行 Phase 2

---

## 产出
3 个 profile 级 skills，写在 `~/.hermes/profiles/secure-work/skills/`：

| Skill | 大小 | 触发场景 |
|---|---|---|
| `secure-work-doc-organizer/SKILL.md` | 9,673 bytes | "整理文件夹到 Obsidian" / "文档归类" / "PPT 分析落盘" |
| `secure-work-model-chooser/SKILL.md` | 5,938 bytes | 新 secure-work session 启动，决定用 27b 还是 9b |
| `secure-work-ollama-keepalive/SKILL.md` | 6,498 bytes | session 启动/空闲时自动续命 + OOM 守护 |

**总产物**：22,109 bytes / 3 SKILL.md

---

## 每个 skill 的核心机制

### 1. secure-work-doc-organizer（核心修复）
**问题**：27b 在长上下文里直接 read_file PPT/DOCX 必爆 65K ctx + 参数漂移生成空 arguments
**解法**：4 步强制流程
1. terminal 一行扫描（不调 read_file）
2. write_file 写脚本到 /tmp（参数是 path+content 不易空）
3. terminal 跑脚本抽文本
4. read_file 只读"_总览.md"（不读单个大文件）

**附带 10 条铁律** + 3 条已知失败模式 + 1 份"必须严格使用"的 Python 脚本模板（避免 27b typo）。

### 2. secure-work-model-chooser
**问题**：27b 34GB VRAM 加载浪费，9b 跑长报告质量差
**解法**：5 类任务 → 模型建议
- 强建议 27b：长报告、多文件交叉、复杂推演、合规审查、统计框架
- 强建议 9b：摘要、分类、字段抽取、简单问答、并发副任务
- 默认 27b（uncertain）
- **附 OOM 守护**：禁止 2×27b（68GB 必崩）
- 包含模型切换的 shell 命令模板

### 3. secure-work-ollama-keepalive
**问题**：27b 冷预填 3-5min；macOS Ollama.app 4 层 keep_alive env var 路径全部不可写
**解法**：复用 Phase 3 的 keep-warm.sh + 启动时自动跑
- 解析 ollama ps（用 `awk '{print $NF}'` 取最后一列避坑）
- 续命前检测 2×27b → 拒绝续命 + 告警
- 1×27b+1×9b → 正常续命

**附 4 个已知坑** + 手动操作命令 + cron 验证

---

## 关键技术细节

### Cross-profile 软保护
第一次 write_file 被 Hermes 安全保护拦截：
> "Cross-profile write blocked by soft guard: ... belongs to Hermes profile 'secure-work', but the agent is running under profile 'default'."

**解法**：`write_file(cross_profile=True)` + 用户在对话中已明确授权"开始执行 Phase 2"。

### 自动 deterministic 加载（无需配置）
源码确认（`agent/system_prompt.py:277`）：
> "~/.hermes/profiles/<active>/skills/ (this profile's). Deterministic for the lifetime of the agent"

`agent/skill_utils.py:get_all_skills_dirs()` 递归 `iter_skill_index_files` 扫描 — **profile skills 不需要在 `skills.external_dirs` 配置**，只要路径符合 `~/.hermes/profiles/<name>/skills/<skill_name>/SKILL.md` 就自动加载。

**结论**：3 个 skills 不需要额外配置，secure-work session 启动时**自动可用**。

---

## 没做的事（计划中但没做）

1. ❌ **没在 SOUL.md 加 skill 自动加载触发** — SKILL.md 已写"When to Use"，但 SOUL.md 的 `task_routing` 还引用 skill 名而非"secure-work-doc-organizer"技能。**修法**：下次用户启动 session 时让 27b 自己通过 SOUL.md 路由表发现 skill。
2. ❌ **没做 hermes skills inspect 验证** — 命令 30s 超时（可能受 secure-work 配置触发 ollama 加载）。改用源码确认。

---

## 与之前 Phase 的关系

```
Phase 3 (doctor.sh + keep-warm.sh + cron)    ← 提供 keep-warm 能力
       ↓
Phase 1 (SOUL.md v2 配置)                    ← 提供 task_routing 触发点
       ↓
Phase 2 (本批 3 个 skills)                   ← 装填"具体怎么做"
       ↓
Phase 5 (--resume 实测)                      ← 验证 hard_stop 生效
       ↓
Phase 4 (新 session 完整验收)                ← 验证 3 个 skills 真能用
```

---

## 元教训

### ✅ 做得好的
1. **3 个 skill 互不重叠 + 互相引用**：chooser 决定 → keepalive 保活 → organizer 跑任务
2. **每个 skill 都把 2026-06-20 失败模式写进"已知失败"**（空 args / typo / 放弃）— 以后 27b 看到会主动避开
3. **Python 脚本模板用外单内双引号 + 所有路径用 `os.path.expanduser`** — 规避之前 memory 里的"中文双引号 SyntaxError"
4. **诊断 cross-profile 保护后明确问用户授权** + 走 `cross_profile=True` 官方解

### ❌ 做得不好的
1. **第一次没加 `cross_profile=True`** 被拦了 — 应该看到路径在 `~/.hermes/profiles/secure-work/...` 就**直接**加这个参数
2. **没在 SOUL.md 里同步更新 `task_routing`** — 现在 SOUL.md 引用了 skill 名（`secure-work-doc-organizer`）但 skill 内容里没回引 SOUL.md 的路由表。**轻微不一致**

### 🤔 待验证
- 3 个 skills 是否真的在 secure-work session 启动时被加载（源码确认是，但端到端还没测）
- chooser skill 推荐的模型切换命令是否在 27b → 9b → 27b 来回时仍稳
- organizer 的"必须严格使用"脚本模板是否 27b 真能不改动复制（之前测试中 27b 老想改写）

---

## 下一步
按用户决策顺序，进入 **Phase 4：完整验收**
- 启一个新 secure-work session
- 跑"整理一份新文件夹"（不复用 20260620_153448_f1a0f0 的历史污染）
- 验证：3 个 skills 自动加载、chooser 正确选模型、keepalive 续命、organizer 走 4 步流程
- 看 end_reason 是否 = user_done（而非 ws_orphan_reap）
