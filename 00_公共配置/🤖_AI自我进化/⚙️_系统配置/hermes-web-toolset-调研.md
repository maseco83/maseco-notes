# Hermes Web Toolset 调研笔记（2026-06-21）

## 关键结论
Hermes 的 `web` toolset **默认就在 `hermes-cli` 默认包里**，含 `web_search` + `web_extract` 两个 tool。
**它现在不是"没开"——是"开了没后端"**。

## 6 个后端（任选一个 API key 就能联网）
| 后端 | 环境变量 | 免费层 |
|---|---|---|
| tavily | TAVILY_API_KEY | 有 |
| exa | EXA_API_KEY | 有 |
| parallel | PARALLEL_API_KEY | 有 |
| firecrawl | FIRECRAWL_API_KEY | 有 |
| **brave-free** | BRAVE_SEARCH_API_KEY | **2000 次/月免费，最便宜上手** |
| searxng | SEARXNG_URL（自托管） | 完全免费 |

## 启用方式
任意一个后端，把 key 写进 `~/.hermes/.env`：
```bash
echo 'BRAVE_SEARCH_API_KEY=你...的 key' >> ~/.hermes/.env
```
**本机 hermes chat 和我下次对话立刻能 `web_search`**。无需重启 CLI、不需改 config.yaml。

## 源码路径（供深挖）
- 注册：`hermes-agent/toolsets.py:91`（"web" toolset）
- 实现：`hermes-agent/tools/web_tools.py`
- 后端选择：`_get_backend()` 依次 fallback：tavily → exa → parallel → firecrawl → brave-free → searxng

## 常见误区
- ❌ "我装了 hermes 但 chat 不能搜" → 不是没装 web toolset，是 .env 没 key
- ❌ "我改 config.yaml 也搜不了" → web toolset 是 env-驱动，不是 config-驱动
- ✅ 装个 brave-free（免费），下次就能搜

## 关联事件
- 2026-06-21 用户配 agnes 时需要查 agnes base URL → 我没联网能力 → 决定调研 → 发现本笔记
