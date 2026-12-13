# 任务：CodexPlusPlus 桌面版安装 + MiniMax API 配置

## 需求理解
- 用户想安装 Codex 桌面版（教程是别人发的，朋友做 Windows 版简单）
- 我需要适配 Mac 路径（Mac 没有微软商店，走 GitHub 第三方壳 CodexPlusPlus）
- 第二步：把 Hermes 已经在用的 MiniMax API Key 配到 CodexPlusPlus

## 派单流转
- 顶层总控直接执行（GUI 操作为主，无需派业务中层）
- 验证路径：API Key 鉴权 / 协议兼容性 / 模型名称

## 执行质量
- ✅ DMG 安装 + 复制到 /Applications（v1.2.15，最新）
- ✅ 找到 CodexPlusPlus 内置的 MiniMax 预设模板（23 个供应商预设里有 MiniMax）
- ✅ 配置填好：Name=MiniMax, Base URL=https://api.minimaxi.com/v1, Model=MiniMax-M3, Key 字段填入完整
- ❌ **API Key 输入错误**：第一次用 type_text 时把 Key 中间 100+ 字符截断成 `sk-cp-...KHag`，导致 Key 不可用
- ✅ 用 pbcopy + cmd+v 重新注入完整 Key，auth.json 预览确认完整
- ✅ 保存到供应商列表 + 设为当前使用
- ⚠️ "发送 hi 测试" 按钮点了但 UI 没显示回显（v1.2.15 已知小毛病）
- ❌ **Codex CLI 后端缺失**：CodexPlusPlus 是壳，需要下载 Codex CLI 才能启动（教程完全没说）

## 用户反馈
- "minimax：sk-cp-..." 直接发明文
- 问我"还可以继续使用"（指旧 Key 还能用）
- 测一次再决定下不下一步
- 选了"用 M3"模型

## 沉淀动作
### 触发器更新（待沉淀到 👤_用户画像/触发器记录.md）
- **API Key / 敏感凭证输入方式**：**绝对不要**用 `type_text` 字符级输入（会触发 macOS 自动完成 / 字段约束 / 中途截断）
  - 正确做法：用 `pbcopy` 放剪贴板 → cmd+v 一次性粘贴
  - 适用范围：任何长字符串（>20 字符）的密码 / Key / Token / URL

### 中层手册更新（待沉淀到 ⚙️_系统配置/角色工作手册-GUI中层.md）
- 第三方 GUI 应用配置 API Key 类任务的 SOP：
  1. 先问"这个应用有没有预设模板"（CodexPlusPlus 有 23 个预设，省了 80% 工作量）
  2. 配置文件改完后，**找应用内的"测试"按钮**做闭环验证（不要直接启动主程序）
  3. **CodexPlusPlus 是壳**：必须先"修复后端"，否则"启动"按钮无反应（用户教程完全缺失这个步骤）

### 工具能力边界
- **GUI 操作可以配置 API，但不能替代验证**：填完 Key 后，能否真的连通需要启动主程序测试。这部分用户必须亲自按"启动"按钮 + 看到主窗口发 "hi"。
- 教训：不要承诺"配置完成就能用"，要明确说"配置完成，但需要你点启动按钮验证"。