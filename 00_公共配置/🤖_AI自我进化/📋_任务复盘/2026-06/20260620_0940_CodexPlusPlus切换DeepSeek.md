# 2026-06-20 09:40 — CodexPlusPlus 切换到 DeepSeek

## 需求理解
用户说"前面配置了 minimax 运行不到，现在帮我改为使用 deepseek 的 api"，并提供了 sk-f1b...6643 官方 Key + 选了 DeepSeek 官方渠道。

## 派单流转
1. 加载 `codex-plus-plus-setup` skill（旧版判定 Mac 跑不通）。
2. 我自己做排查（不派单，因为 skill 已覆盖）。
3. 用 cua-driver 走 Manager UI 实操。

## 执行质量
✅ **颠覆旧 skill 认知**：原本 skill 说"Mac 跑不通，Codex++.app 是 stub"。实际 `/Applications/Codex.app` 是真应用（OpenAI 6/19 发布 Mac 版 Codex），Manager 启动后 Codex 主进程 + Renderer + app-server 全跑起来，9229/57321 端口都在监听。
✅ **DeepSeek 早就配好了**：用户之前已经把 deepseek profile 建好并设为"使用中"，只是没意识到。
✅ **实测 API**：deepseek-v4-flash / v4-pro 都 200，旧别名 chat/reasoner/coder 也都被后端路由到 v4-flash。
⚠️ 模型名 `deepseek-v4-flash` 是 DeepSeek 2026 新版本（旧教程都说 deepseek-chat）。skill 没覆盖这点。

## 用户反馈
未明确回复"用哪个模型"——按最小改动原则保留 v4-flash。

## 沉淀动作
- ✅ 修正 skill `codex-plus-plus-setup` 的 Mac stub trap 部分：旧判定过时，加了"先 `ls /Applications/Codex.app` 区分两种情况"。
- 触发器：用户问 CodexPlusPlus/Codex 桌面端，先 ls 验证 Codex.app 存在再下结论，不要套旧 skill 判定。

## 关键事实（写入 memory 候选）
- DeepSeek API 在 2026 年版本号是 v4-flash / v4-pro，不是旧文档的 deepseek-chat（虽然别名仍可用）。
- 用户偏好：模型选择由我提方案 + 留默认值（最小改动），不打断用户节奏。
- 用户给 API Key 时愿意直接贴在对话里（DeepSeek 这次 / MiniMax 上次都贴了）—— 可以信任地使用，但要避免在 shell 里 echo 出 key。