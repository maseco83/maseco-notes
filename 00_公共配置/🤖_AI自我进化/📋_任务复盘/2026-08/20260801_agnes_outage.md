# Agnes 服务端连接故障诊断

**发现时间**：2026-08-01 20:XX
**问题**：Hermes 客户端 + 浏览器均无法访问 apihub.agnes-ai.com

## 根因
`apihub.agnes-ai.com` 端点（128.242.240.244）服务端不可达。DNS 正常解析，
但 TCP 握手直接超时 8 秒（HTTP 000），浏览器同样无法登录。

**判定**：服务端/网络层问题（被墙/维护/挂掉），不是 key 问题。

## 关联端点状态
- `apihub.agnes-ai.com` → 128.242.240.244 ❌ TCP 超时
- `platform.agnes-ai.cn` → 129.211.236.156 ✅ 通，但只是官网 HTML，不是 API
- `agnes-ai.com` → 118.107.180.216 ✅ 主站

## 影响
首选模型 Agnes-2.0-Flash 暂时不可用。fallback 链自动接管（当前链上只有
deepseek-v4-flash 一条），对话能继续但不消耗 Agnes 免费配额。

## 建议
- 等 Sapiens AI 服务端恢复（通常几小时~1天）
- 临时方案：hermes fallback 链兜底已生效，正常用
- 反馈渠道：Sapiens AI 客服（把根因报告发过去）

## 操作记录
- 2026-08-01：发现 Agnes 端点不可达，确认 TCP 超时
- 已实测 fallback 链：Agnes 失败 → deepseek-v4-flash 自动接管
