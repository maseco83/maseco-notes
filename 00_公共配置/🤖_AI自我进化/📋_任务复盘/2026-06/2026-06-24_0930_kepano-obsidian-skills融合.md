# 2026-06-24 学习 kepano obsidian-skills 并融合进化

## 需求理解
用户要求学习 Obsidian 创始人 kepano 最新发布的 obsidian-skills 仓库（GitHub 7K+ stars），从中提取设计理念，形成自我进化的 skill。

## 派单流转
顶层直接完成——无需委派。先 web_search 定位仓库 → web_extract 获取 5 个 skill 全文 → git clone 深入查看目录结构 → 对比现有 obsidian skill → 实施融合。

## 执行质量
### kepano 设计的核心精华（学到什么）：
1. **Agent Skills Specification 标准格式**：`---name/description---` frontmatter + 结构化 workflow + 明确的 trigger 条件
2. **渐进式披露（Progressive Disclosure）**：主 SKILL.md 只放 workflow + 关键示例，详细参考表抽到 `references/` 子目录。本次新建了 `obsidian-references` skill 承载深度参考。
3. **Validation step 嵌入每个 workflow**：创建后必须验证（OFM→Reading View、Bases→YAML 语法、Canvas→JSON 解析 + ID 唯一性）
4. **Pitfall 驱动设计**：每个坑显式标注（Duration 类型陷阱、换行符陷阱、YAML 引号规则、null 检查）
5. **专用 format 全覆盖**：`.base`（Bases/数据库视图）、`.canvas`（JSON Canvas/可视化）、`.md`（OFM 标记语言）
6. **Quality Score 驱动迭代**：kepano 团队用 tessl 评估工具将 skills 从 71%-83% 提升到 94%-100%

### 融合成果（做了什么）：
1. **扩展了 obsidian skill 的 description**：从单一"读写笔记"升级为覆盖 OFM/Bases/Canvas/CLI/Defuddle 的全能 skill
2. **新增 Part 2-5 四大模块**：
   - Part 2: OFM 创作工作流（6 步 workflow + 完整示例）
   - Part 3: Bases + JSON Canvas 高级格式（含 pitfall 标注 + 验证清单）
   - Part 4: Obsidian CLI 常用模式
   - Part 5: Defuddle 网页提取
3. **新建 obsidian-references skill**：承载深度参考表（callouts 全列表、embeds 变体、Bases 函数大全、JSON Canvas 示例模式）
4. **保留了原有 Vault 管理深度**：路径验证、3 道闸协议、敏感文件扫描、子代理写盘安全等不丢失

## 沉淀动作
### Phase 1（首轮融合）
- ✅ 更新 `obsidian` skill frontmatter description 覆盖全部 5 个子能力
- ✅ 在 skill 中新增 Part 2-5（OFM、Bases、Canvas、CLI、Defuddle）
- ✅ 在 skill 中显式标注 kepano 灵感来源和渐进式披露架构

### Phase 2（拆分独立 skill）
- ✅ 创建 `obsidian-callouts` — callouts 全类型列表、折叠、嵌套规则
- ✅ 创建 `obsidian-embeds` — embed 语法变体、图片尺寸、PDF 页码、transclusion
- ✅ 创建 `obsidian-properties` — frontmatter 属性类型、Bases 映射表、pitfalls
- ✅ 创建 `obsidian-bases-formulas` — 完整函数参考（Date/String/Number/List/Duration/Conditional）
- ✅ 创建 `obsidian-json-canvas` — 节点/边规格、颜色预设、布局指南、验证清单
- ✅ 删除占位 skill `obsidian-references`（被拆分为上述 5 个独立 skill）

### 最终 Skill 矩阵
| Skill | 职责 | 加载条件 |
|-------|------|---------|
| `obsidian` | 主 skill — Vault 管理 + OFM 工作流 + 高级格式概览 | 默认加载 |
| `note-taking/obsidian-callouts` | Callouts 全类型 + 折叠 + 嵌套 | 用户提到 callout/highlight |
| `note-taking/obsidian-embeds` | Embed 语法变体 + 图片/PDF/transclusion | 用户提到 embed/图片嵌入 |
| `note-taking/obsidian-properties` | Frontmatter 属性 + Bases 类型映射 | 用户提到 frontmatter/属性/Bases |
| `note-taking/obsidian-bases-formulas` | Bases 公式函数大全 + Duration 陷阱 | 用户提到 .base 文件/公式 |
| `note-taking/obsidian-json-canvas` | Canvas 节点/边/颜色/布局 | 用户提到 .canvas/画布/思维导图 |

### Phase 3（用户纠正 → 触发器 #32）
- ❌ **首次创建违规**：Phase 2 创建的 5 个 skill 没带 `category` 参数，错误地落在 `~/.hermes/skills/` 顶层
- ✅ **修正**：删除 5 个顶层 skill，用 `category='note-taking'` 重新创建
- ✅ **验证**：`ls ~/.hermes/skills/` 顶层已无 obsidian 路径
- ✅ **触发器记录**：写入 `00_公共配置/👤_用户画像/触发器记录.md`（#32/#33/#34），涵盖 Skill 分类、副标题违规、记忆污染三重问题
- ✅ **记忆修正**：更新记忆，明确标注 `00_公共配置` 不带副标题

## 触发器记录
- 触发器 #32（本次） — Skill 顶层乱放，必须先 ls 现有分类再 create，必须传 category 参数
- 触发器 #33 — `00_公共配置` 副标题违规 + 第 6 个顶层目录（结构性破坏）
- 触发器 #34 — 记忆污染导致写错路径（记忆优先级低于 ls 实际结果）
