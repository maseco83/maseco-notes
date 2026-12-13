---
title: Hermes Skills 技能清单
created: 2026-08-29
updated: 2026-08-29
tags: [hermes, skills, 技能清单, 参考手册]
---

# Hermes Skills 技能清单

> 本文件汇总当前 Hermes Agent 已安装的所有技能，便于快速查阅触发条件和核心能力。
> 
> 技能路径：`~/.hermes/skills/<技能名>/SKILL.md`

---

## 📋 总览

| 分类 | 技能数 |
|---|---|
| Apple 生态 | 5 |
| AI 代理协作 | 7 |
| 消费电子 | 2 |
| 创意与视觉 | 13 |
| 数据科学 | 1 |
| DevOps/工具 | 3 |
| 开发工具 | 2 |
| 邮件 | 2 |
| GitHub | 7 |
| Hermes 原生 | 6 |
| 媒体处理 | 6 |
| MLOps/模型 | 10 |
| 笔记管理 | 11 |
| 生产力工具 | 18 |
| 研究 | 7 |
| 智能家居 | 1 |
| 社交媒体 | 1 |
| 软件开发 | 9 |
| 任务管理 | 2 |
| YoooClaw 插件 | 14 |
| **其他/自定义** | 10 |
| **总计** | **~139** |

---

## 🔧 Hermes 原生技能

### `wan-weigang-modern-thinking-tools-100`
- **描述**：万维钢·现代思维工具100讲
- **触发条件**：复杂分析、决策、预测、学习、合作、组织、系统、人生问题
- **核心能力**：为问题自动选择1个主工具及至多3个补充工具，输出结论、机制、权衡、行动与更新条件
- **不适用**：简单事实查询、翻译、格式转换、低判断执行

### `ai-team-management`
- **描述**：多层 AI 委派系统设计与自进化规则
- **触发条件**：用户要求设计/搭建/优化"总助理+主管+执行"三层架构
- **核心能力**：顶层编排 → 中层领域代理 → 底层执行器，含复盘日志、触发式手册更新、用户画像校准
- **关键约定**：图像先经 Image-Relay 中转，顶级只负责路由和最终 QA

### `layered-planning`
- **描述**：复杂/困难任务分层策划工作流
- **触发条件**：用户说"困难任务""分层策划""先分析再规划"
- **核心能力**：分析层(Flash)→规划层(Pro)→执行层(Flash)→验证层(Flash)，确保高智力决策用对模型

### `reasonix-bridge`
- **描述**：Hermes Agent 与 Reasonix (DeepSeek-V4-Flash 编码代理) 的桥梁
- **触发条件**：工程任务、代码生成、代码审查、无头自动化
- **核心能力**：`reasonix run`（一次性）、`reasonix serve`（HTTP+SSE长会话）、`reasonix acp`（ACP协议）

### `hermes-agent`
- **描述**：配置、扩展或贡献 Hermes Agent
- **触发条件**：用户问 Hermes 自身配置、模型接入、工具启用、技能管理
- **核心能力**：权威文档参考，覆盖 config.yaml 结构、provider 接入、toolset 管理、skill 编写规范

### `hermes-api-strategy`
- **描述**：Hermes API 提供商选择、成本优化与多提供商编排战略
- **触发条件**：用户问"选哪个模型""怎么省钱""DeepSeek vs MiniMax vs GLM"
- **核心能力**：模型对比、缓存优先经济策略、官网直供 vs 中转站决策、按用户工作量分配资源

### `cron-push-channels`
- **描述**：Cron 任务推送通知到用户手机
- **触发条件**：用户要求"每天 X 点提醒我""定时推送通知"
- **核心能力**：通道选择（Telegram/Discord/iMessage/企业微信）、CLI 配置、权限坑、prompt 设计

---

## 📝 任务与笔记管理

### `task-management`
- **描述**：统一任务管理——手写录入、清单生成、复盘总结
- **触发条件**：自然语言录入待办、拍照识别、日报/周月分析
- **核心能力**：任务创建、状态变更、命名规范（`task-NN_中文名称`）、双写铁律（JSON+Obsidian卡片）

### `task-query`
- **描述**：只读任务查询，生成结构化待办清单
- **触发条件**：用户问"我今天有什么任务""列出优先事项"
- **核心能力**：从 `tasks_data.json` + Obsidian 源文件提取数据，不修改任何数据

### `obsidian`
- **描述**：完整 Obsidian vault 管理与笔记创建
- **触发条件**：创建/编辑笔记、管理 vault 结构、使用 wikilinks/callouts/properties
- **核心能力**：文件系统优先操作、YAML frontmatter、嵌入式内容、CLI 交互、vault 路径解析（双 vault 陷阱）

### `obsidian-bases-formulas`
- **描述**：Obsidian Bases 公式语法完全参考
- **触发条件**：创建或编辑 `.base` 文件、写 Bases 公式、调试过滤器/公式错误
- **核心能力**：Date/String/Number/List/Duration/Conditional 函数、YAML 引用规则

### `obsidian-bidirectional-links`
- **描述**：构建双向链接网络
- **触发条件**：用户说"加双链接""整理笔记""建一个 XXX 笔记库"
- **核心能力**：4层 MOC 结构（主题索引+人物/概念MOC+内容笔记+反向链接）、6段内容笔记结构

### `obsidian-callouts`
- **描述**：Obsidian callout 类型完全参考
- **触发条件**：创建或编辑高亮信息块
- **核心能力**：13种类型、自定义标题、折叠语法、嵌套规则

### `obsidian-embeds`
- **描述**：Obsidian 嵌入语法完全参考
- **触发条件**：嵌入其他笔记、图片、PDF 内容
- **核心能力**：笔记嵌入、章节/块嵌入、图片大小调整、PDF 页面定位、属性转导

### `obsidian-html-dashboard`
- **描述**：在 Obsidian vault 上构建单文件 HTML 看板
- **触发条件**：用户要"基于 vault 数据的网页看板""任务看板""项目追踪器"
- **核心能力**：Python HTTP 服务器 + watchdog 双向同步、REST API、YAML frontmatter 解析、Chart.js 统计

### `obsidian-json-canvas`
- **描述**：Obsidian JSON Canvas (.canvas 文件) 完全参考
- **触发条件**：创建可视化看板、思维导图、流程图
- **核心能力**：节点类型（文本/文件/链接/分组）、边规格、ID 生成、颜色、布局指南

### `obsidian-properties`
- **描述**：Obsidian properties (frontmatter/YAML) 完全参考
- **触发条件**：创建笔记 frontmatter、设置属性、设计 Bases 过滤器
- **核心能力**：所有内置属性类型、自定义属性、Bases 属性类型映射

### `obsidian-tasks-kanban`
- **描述**：管理 Obsidian Tasks 插件看板
- **触发条件**：构建看板、聚合多文件夹任务、管理 Tasks 插件
- **核心能力**：任务文件创建、Tasks 查询块编写、跨类别看板维护

### `obsidian-vault-structure-maintenance`
- **描述**：Obsidian 结构整理与维护
- **触发条件**：用户说"整理结构""文件太乱""看板重复""待办来源不一致"
- **核心能力**：vault 审计、任务去重合并、健康/医疗记录整理、索引文件创建、frontmatter 统一

### `personal-notes-synthesis`
- **描述**：从个人笔记库提炼行为心理学洞察报告
- **触发条件**：用户说"分析我的笔记""deep analysis of my notes""看看我的笔记库能告诉我什么"
- **核心能力**：两阶段抽样（元报告+深挖）、四维画像提取（ profile/insights/pain points/行动建议）

---

## 💻 开发与工程

### `reasonix-bridge`
- **描述**：Hermes 与 Reasonix (DeepSeek-V4-Flash) 的桥梁
- **触发条件**：工程任务、代码生成、代码审查
- **核心能力**：`reasonix run`（一次性）、`reasonix serve`（HTTP+SSE）、`reasonix acp`（ACP 协议）

### `learn-oss-project`
- **描述**：学习、审计和评估开源项目
- **触发条件**：用户说"学习这个项目""audit X""跑通 XX""study this repo"
- **核心能力**：克隆、安装、测试所有功能、识别架构模式、生成结构化报告

### `macos-system-troubleshooting`
- **描述**：macOS 系统级问题诊断与修复
- **触发条件**：剪贴板同步失败、Handoff 断开、AirDrop 找不到设备、iCloud 不同步
- **核心能力**：Apple 生态连接性、蓝牙配对、Wi-Fi 冲突、跨设备连续性功能

### `doc-to-md-converter`
- **描述**：批量将 Word/PDF/压缩包转 Markdown
- **触发条件**：转 md、转化资料
- **核心能力**：保持目录结构、自动跳过已转化文件、中文内容优化

### `exam-paper-pdf`
- **描述**：生成可打印的中文试卷 PDF
- **触发条件**：用户要求"出试卷""生成考试题""打印版试卷"
- **核心能力**：fpdf2 排版、中文字体、答案页、答题空间

---

## 🎨 创意与设计

### `architecture-diagram`
- **描述**：深色主题 SVG 架构图/云图/基础设施图
- **触发条件**：需要画架构图、系统图、部署图
- **核心能力**：HTML 输出、SVG 渲染、深色主题

### `ascii-art`
- **描述**：ASCII 艺术生成
- **触发条件**：需要 ASCII 艺术、终端艺术、文本图形
- **核心能力**：pyfiglet、cowsay、boxes、图片转 ASCII

### `baoyu-infographic`
- **描述**：信息图生成（21 种布局 × 21 种风格）
- **触发条件**：需要信息图、数据可视化、 infographic
- **核心能力**：多种布局风格、中文支持

### `claude-design`
- **描述**：设计一次性 HTML 产物（落地页、演示稿、原型）
- **触发条件**：用户要求"做一个 landing page""设计一个 demo""画个原型"
- **核心能力**：HTML/CSS/JS 单文件、响应式设计

### `comfyui`
- **描述**：通过扩散工作流生成图像、视频和音频
- **触发条件**：需要 AI 生成图像/视频/音频
- **核心能力**：ComfyUI 工作流设计、节点配置

### `design-md`
- **描述**：撰写和验证 Google DESIGN.md token spec 文件
- **触发条件**：需要创建设计规范文档
- **核心能力**：DESIGN.md 格式、token spec 验证

### `excalidraw`
- **描述**：手绘风格 Excalidraw JSON 图
- **触发条件**：需要快速草图、架构图、流程图
- **核心能力**：Excalidraw JSON 格式、手绘风格、架构/流/序列图

### `humanizer`
- **描述**：人性化文本——去除 AI 腔、添加真实语气
- **触发条件**：文本太像 AI 生成的、需要更自然的表达
- **核心能力**：去除 AI 常用词、添加口语化表达、调整句式

### `manim-video`
- **描述**：Manim CE 数学/算法动画
- **触发条件**：需要制作 3Blue1Brown 风格的数学动画
- **核心能力**：Python 脚本生成、数学可视化

### `p5js`
- **描述**：p5.js 素描——生成艺术、着色器、交互、3D
- **触发条件**：需要创意编程、交互式可视化、生成艺术
- **核心能力**：p5.js 框架、WebGL、着色器

### `popular-web-designs`
- **描述**：54 个真实设计系统（Stripe、Linear、Vercel）作为 HTML/CSS
- **触发条件**：需要参考优秀设计、复刻知名 UI
- **核心能力**：设计系统解析、CSS 实现

### `pretext`
- **描述**：构建无 DOM 的创意浏览器演示
- **触发条件**：需要纯文本布局的创意 demo
- **核心能力**：DOM-free 文本布局、创意展示

### `sketch`
- **描述**：一次性 HTML 草图——2-3 个设计变体对比
- **触发条件**：快速原型、设计选项对比
- **核心能力**：多版本草图、快速迭代

---

## 🔍 研究与信息获取

### `anysearch`
- **描述**：实时搜索引擎——网页搜索、垂直领域搜索、并行批量搜索、URL 内容提取
- **触发条件**：需要搜索信息、查新闻、验证事实、读取网页内容
- **核心能力**：通用搜索 + 垂直领域（金融/学术/ travel/健康/代码/法律等）、并行批量查询

### `arxiv`
- **描述**：arXiv 论文搜索
- **触发条件**：需要查找 AI/ML/CS 领域学术论文
- **核心能力**：按关键词/作者/类别/ID 搜索

### `blocked-page-recovery`
- **描述**：恢复被屏蔽/付费墙/WAF 保护的页面
- **触发条件**：网页无法访问、被墙、需要绕过限制
- **核心能力**：多 fallback 源、缓存恢复

### `blogwatcher`
- **描述**：监控博客和 RSS/Atom 订阅源
- **触发条件**：需要跟踪博客更新、RSS 订阅管理
- **核心能力**：blogwatcher-cli 工具、定时检查

### `competitor-news-monitor`
- **描述**：监控指定公司的重大新闻
- **触发条件**：需要跟踪竞品动态、行业-news
- **核心能力**： cited digests、来源标注

### `grounded-citations`
- **描述**：答案和文档的来源锚定
- **触发条件**：需要可验证的引用、避免编造
- **核心能力**：来源追溯、引用格式

### `llm-wiki`
- **描述**：Karpathy 的 LLM Wiki——构建/查询互联 Markdown 知识库
- **触发条件**：需要构建 LLM 知识图谱、查询概念关系
- **核心能力**：实体链接、概念图谱、Markdown 存储

### `polymarket`
- **描述**：查询 Polymarket 预测市场
- **触发条件**：需要查看预测市场数据、概率价格
- **核心能力**：市场查询、订单簿、历史价格

### `storm-deep-research`
- **描述**：STORM 多视角深度研究框架
- **触发条件**：用户说"按 STORM 角度研究""多视角扫描"
- **核心能力**：4阶段流程——5专家扫描、矛盾分析、综合简报、教授级自审

### `critical-thinking-research`
- **描述**：批判性思维科普资料整理与来源验证
- **触发条件**：需要认知偏差、逻辑谬误的权威文献引用
- **核心能力**：科普写作规范、来源验证、文献引用

---

## 📊 数据分析与 MLOps

### `jupyter-live-kernel`
- **描述**：通过实时 Jupyter kernel 进行迭代 Python 开发
- **触发条件**：需要交互式 Python 环境、数据探索
- **核心能力**：hamelnb、持久化内核状态

### `huggingface-hub`
- **描述**：HuggingFace hf CLI——模型/数据集搜索、下载、上传
- **触发条件**：需要访问 HuggingFace 模型库
- **核心能力**：模型搜索、下载、上传、数据集管理

### `llama-cpp`
- **描述**：llama.cpp 本地 GGUF 推理 + HF Hub 模型发现
- **触发条件**：需要本地运行量化模型
- **核心能力**：GGUF 格式、量化选择、HF Hub 集成

### `local-llm-deployment`
- **描述**：通过 Ollama、vLLM、llama.cpp 等部署本地 LLM
- **触发条件**：需要本地部署大语言模型
- **核心能力**：上下文长度陷阱、量化权衡、硬件 sizing

### `local-llm-fleet-ollama`
- **描述**：在 Apple Silicon 多 Profile Hermes  setup 下操作本地 Ollama 舰队
- **触发条件**：选择主模型、 sizing VRAM、调试卡住/断开的会话
- **核心能力**：模型选择、上下文预算、并发数学、keep-alive 技巧

### `serving-llms-vllm`
- **描述**：vLLM 高吞吐量 LLM 推理服务
- **触发条件**：需要部署高性能 LLM 服务
- **核心能力**：OpenAI API 兼容、量化、批处理

### `weights-and-biases`
- **描述**：W&B 实验跟踪
- **触发条件**：需要记录 ML 实验、sweeps、模型注册
- **核心能力**：实验日志、超参数扫描、仪表板

### `image-vision-fallback`
- **描述**：vision_analyze 失败时的多级 fallback 方案
- **触发条件**：云端视觉 API 报错、需要本地 OCR
- **核心能力**：4级 fallback 链：云端 vision → Ollama vision → macOS Vision framework → 询问用户

### `segment-anything-model`
- **描述**：SAM 零样本图像分割
- **触发条件**：需要图像分割、对象提取
- **核心能力**：点选/框选/掩码分割

### `audiocraft-audio-generation`
- **描述**：AudioCraft——MusicGen 文本到音乐、AudioGen 文本到声音
- **触发条件**：需要 AI 生成音乐或音效
- **核心能力**：文本提示生成、音频合成

### `evaluating-llms-harness`
- **描述**：lm-eval-harness LLM 基准测试
- **触发条件**：需要评估模型性能（MMLU、GSM8K 等）
- **核心能力**：标准基准测试、结果对比

---

## 🏢 生产力与办公

### `document-to-action-items`
- **描述**：从文档中提取引用的义务、截止日期、任务
- **触发条件**：需要提取文档中的待办事项、承诺
- **核心能力**：义务识别、截止日期提取、任务结构化

### `meeting-action-items`
- **描述**：将会议记录转化为有引用支撑的决策、负责人、ticket
- **触发条件**：需要整理会议纪要、提取行动项
- **核心能力**：决策提取、责任人分配、ticket 创建

### `content-niche-research`
- **描述**：内容细分市场调研
- **触发条件**：用户说"想做公众号先调研""研究内容方向""调研 X 方向"
- **核心能力**：竞品分析、内容模式研究、失败案例学习、go/no-go 简报

### `niche-content-agent`
- **描述**：自动化垂类内容生产 pipeline
- **触发条件**：用户说"build me an AI agent for 公众号""做副业自动写公众号"
- **核心能力**：Andrew Ng 4模式代理设计、LLM-as-Judge 评估、cron 调度、Obsidian 知识库

### `wechat-article`
- **描述**：将研究成果转化为可发布的公众号文章
- **触发条件**：需要将报告/数据转化为公众号文章
- **核心能力**：STORM 研究→文章转换、数据驱动调查、观点分析

### `weekly-review-planning`
- **描述**：每周重置——承诺、停滞工作、下周计划
- **触发条件**：用户需要周回顾、周计划
- **核心能力**：承诺检查、停滞工作识别、下周规划

### `hermes-cron-push-notifications`
- **描述**：通过 Hermes cron 调度周期性推送通知
- **触发条件**：需要每日/定期提醒、警报、通知
- **核心能力**：多通道推送（iMessage/Telegram/企业微信）、LLM-SILENT 陷阱规避

### `product-price-monitor`
- **描述**：商品价格监控
- **触发条件**：需要跟踪商品、机票、 listings 价格
- **核心能力**：目标价格警报、历史价格记录

### `pdf-report-generation`
- **描述**：从结构化文本生成可打印 PDF
- **触发条件**：需要生成报告、试卷、学习资料 PDF
- **核心能力**：reportlab 精确布局控制

### `powerpoint`
- **描述**：创建、读取、编辑 .pptx 演示文稿
- **触发条件**：需要制作 PPT、修改演示文稿
- **核心能力**：python-pptx、模板应用、内容编辑

### `xlsx`
- **描述**：创建、读取、编辑 Excel .xlsx 工作簿和 CSV
- **触发条件**：需要处理 Excel 文件、CSV 数据
- **核心能力**：多工作表、公式、格式化

### `xlsx-merge-match`
- **描述**：批量合并多个格式一致的 Excel 表格
- **触发条件**：用户说"合并表格""匹配人员清册"
- **核心能力**：格式对齐、人员匹配、批量处理

### `md-to-pdf-watermark`
- **描述**：将 Markdown 转为带水印的 PDF
- **触发条件**：需要中文 PDF 输出、版权保护
- **核心能力**：中文字体、水印、自动分页、表格支持

### `nano-pdf`
- **描述**：通过自然语言提示编辑现有 PDF
- **触发条件**：需要修改 PDF 内容、填写表单
- **核心能力**：自然语言指令、文本编辑

### `pdf`
- **描述**：创建、读取、合并、填写和保护 PDF 文件
- **触发条件**：需要处理 PDF 文件
- **核心能力**：多格式支持、安全保护

### `ocr-and-documents`
- **描述**：从 PDF/扫描件提取文本
- **触发条件**：需要 OCR、提取扫描文档文字
- **核心能力**：pymupdf、marker-pdf

### `email-inbox-triage`
- **描述**：收件箱分类与优先级排序
- **触发条件**：需要整理邮件、起草安全回复
- **核心能力**：线程优先级、草稿安全生成

### `himalaya`
- **描述**：Himalaya CLI——终端 IMAP/SMTP 邮件
- **触发条件**：需要在终端管理邮件
- **核心能力**：命令行邮件客户端

### `google-workspace`
- **描述**：Gmail、Calendar、Drive、Docs、Sheets 集成
- **触发条件**：需要操作 Google 服务
- **核心能力**：gws CLI、Python 集成

### `notion`
- **描述**：Notion API + ntn CLI
- **触发条件**：需要操作 Notion 页面、数据库
- **核心能力**：pages、databases、markdown、Workers

### `airtable`
- **描述**：Airtable REST API
- **触发条件**：需要操作 Airtable 记录
- **核心能力**：CRUD、过滤器、upsert

### `box`
- **描述**：Box 云文件管理
- **触发条件**：需要管理 Box 云存储
- **核心能力**：文件共享、搜索、元数据

### `maps`
- **描述**：地理编码、POI、路线、时区
- **触发条件**：需要地图服务、路线规划
- **核心能力**：OpenStreetMap、OSRM

### `session-librarian`
- **描述**：按提示组织会话——查找、重命名、归档、修剪
- **触发条件**：需要整理历史会话
- **核心能力**：会话管理、批量操作

---

## 🎮 娱乐与媒体

### `gif-search`
- **描述**：通过 Tenor API 搜索/下载 GIF
- **触发条件**：需要 GIF 动图
- **核心能力**：curl + jq、Tenor 搜索

### `heartmula`
- **描述**：HeartMuLa——Suno 风格歌曲生成
- **触发条件**：需要 AI 生成歌曲
- **核心能力**：歌词+标签生成音乐

### `songsee`
- **描述**：音频频谱图/特征提取
- **触发条件**：需要分析音频特征
- **核心能力**：mel、chroma、MFCC

### `youtube-content`
- **描述**：YouTube 字幕转摘要、线程、博客
- **触发条件**：需要处理 YouTube 视频内容
- **核心能力**：字幕提取、内容转换

### `dedao-getnotes-integration`
- **描述**：得到大脑（GetNotes）App 与 Obsidian 集成
- **触发条件**：需要同步得到大脑笔记
- **核心能力**：API 逆向分析、数据同步、分类导出

### `douyin-video-text-extractor`
- **描述**：提取抖音视频文本
- **触发条件**：需要抖音视频字幕
- **核心能力**：得到大脑中转、浏览器自动化

---

## 🏠 智能家居与物联网

### `openhue`
- **描述**：Philips Hue 灯光控制
- **触发条件**：需要控制智能灯光
- **核心能力**：场景切换、房间管理、CLI 控制

---

## 📱 社交媒体

### `xurl`
- **描述**：X/Twitter CLI 工具
- **触发条件**：需要搜索/发布推文、DM、媒体
- **核心能力**：raw post search、posting、DM、media

---

## 🛠️ 软件开发生命周期

### `codebase-inspection`
- **描述**：使用 pygount 检查代码库
- **触发条件**：需要统计 LOC、语言分布、比例
- **核心能力**：代码度量、语言分析

### `github-auth`
- **描述**：GitHub 认证设置
- **触发条件**：需要配置 GitHub 访问
- **核心能力**：HTTPS tokens、SSH keys、gh CLI login

### `github-code-review`
- **描述**：PR 代码审查
- **触发条件**：需要审查代码变更
- **核心能力**：diff 分析、行内评论

### `github-issue-to-pr`
- **描述**：从 Issue 到 PR 的完整流程
- **触发条件**：需要处理 GitHub issue
- **核心能力**：诚实 CI 状态、验证 PR

### `github-issues`
- **描述**：GitHub Issue 管理
- **触发条件**：需要创建/分类/标签/分配 issue
- **核心能力**：gh CLI、REST API

### `github-pr-workflow`
- **描述**：GitHub PR 生命周期
- **触发条件**：需要管理 PR 流程
- **核心能力**：分支、提交、CI、合并

### `github-repo-management`
- **描述**：Git 仓库管理
- **触发条件**：需要克隆/创建/fork 仓库
- **核心能力**：remotes、releases、标签管理

### `dogfood`
- **描述**：Web 应用探索性 QA
- **触发条件**：需要测试 web 应用、找 bug
- **核心能力**：证据收集、问题报告

### `hermes-agent-skill-authoring`
- **描述**：编写 in-repo SKILL.md 文件
- **触发条件**：需要创建新 skill
- **核心能力**：frontmatter 结构、规范遵循

### `inspecting-hermes-desktop-dom`
- **描述**：通过 CDP 读取 Hermes 桌面 DOM/CSS
- **触发条件**：需要调试 Hermes UI
- **核心能力**：DOM 检查、CSS 审查

### `node-inspect-debugger`
- **描述**：Node.js 调试
- **触发条件**：需要调试 Node.js 应用
- **核心能力**：--inspect、Chrome DevTools Protocol CLI

### `plan`
- **描述**：将 markdown 计划写入 `.hermes/plans/`
- **触发条件**：需要制定计划但不执行
- **核心能力**：计划文档、无执行

### `python-debugpy`
- **描述**：Python 调试
- **触发条件**：需要调试 Python 代码
- **核心能力**：pdb REPL、debugpy 远程 (DAP)

### `requesting-code-review`
- **描述**：提交前代码审查
- **触发条件**：需要预提交审查
- **核心能力**：安全扫描、质量门禁、自动修复

### `simplify-code`
- **描述**：并行 4-agent 清理最近代码变更
- **触发条件**：需要清理代码
- **核心能力**：多代理并行、代码简化

### `spike`
- **描述**：验证想法的一次性实验
- **触发条件**：需要在构建前验证想法
- **核心能力**：throwaway 实验、可行性验证

### `systematic-debugging`
- **描述**：4阶段根因调试
- **触发条件**：需要系统性调试
- **核心能力**：理解 bug→定位→修复→验证

### `test-driven-development`
- **描述**：TDD 工作流
- **触发条件**：需要遵循 RED-GREEN-REFACTOR
- **核心能力**：测试优先、重构纪律

---

## 🤖 自主代理与协作

### `agentic-content-pipeline`
- **描述**：周期性 AI 驱动内容发布 pipeline
- **触发条件**：用户说"定期收集资料然后写公众号""AI 自动写公众号"
- **核心能力**：自动收集（RSS/爬虫/微信）→ 分析 → 多平台写作 → 评估 → cron 定时发布

### `claude-code`
- **描述**：委派编码到 Claude Code CLI
- **触发条件**：需要使用 Claude Code 进行编码
- **核心能力**：特性开发、PR 生成

### `codex`
- **描述**：委派编码到 OpenAI Codex CLI
- **触发条件**：需要使用 Codex 进行编码
- **核心能力**：特性开发、PR 生成

### `computer-use`
- **描述**：后台优先驱动桌面
- **触发条件**：需要控制鼠标/键盘/截图
- **核心能力**：背景操作、信号升级

### `opencode`
- **描述**：委派编码到 OpenCode CLI
- **触发条件**：需要使用 OpenCode 进行编码
- **核心能力**：特性开发、PR 审查

### `top-agent-self-discipline`
- **描述**：顶层 AI 代理的自律机制
- **触发条件**：代理需要委托工作、完成多步骤任务
- **核心能力**：承诺-执行解耦检测、长会话退化预警、自动升级规则

### `merge-reconciler`
- **描述**：代理合并冲突的中立第三方解决
- **触发条件**：需要解决代理间冲突
- **核心能力**：中立裁决、冲突调解

---

## 📦 任务管理细化

### `phone-notification-auto-task`
- **描述**：从手机通知构建 Obsidian 任务
- **触发条件**：需要将通知自动转为待办
- **核心能力**：通知解析、任务创建

### `notification-task-pipeline`
- **描述**：手机通知 → Obsidian 自动建任务卡管道
- **触发条件**：需要自动化通知→任务流程
- **核心能力**：yoooclaw + cron + 双写 + state 防重

---

## 🛒 副业与商业

### `solo-business-automation`
- **描述**：一人公司自动化"需求提取→分析→ fulfillment→交付"微循环
- **触发条件**：用户提到闲鱼自动化、自动获取需求、虚拟商品自动发货
- **核心能力**：产品选择、cron 需求监控、本地 LLM 分析、闲管家集成、合规风险评估

### `solo-business-plan`
- **描述**：一人公司/独立创始人商业计划分析与优化
- **触发条件**：需要评估商业计划可行性
- **核心能力**：需求源验证、冷启动可行性、垂直对齐

### `xianyu-shop-setup`
- **描述**：闲鱼虚拟商品店铺全流程运营
- **触发条件**：需要开设闲鱼虚拟商品店
- **核心能力**：店铺设置、文案撰写、PDF生成+水印、封面设计、定价策略

### `price-tracking`
- **描述**：价格追踪系统
- **触发条件**：需要跟踪商品价格、分析折旧趋势
- **核心能力**：电商爬虫、SQLite 存储、对比报告

### `market-price-research`
- **描述**：产品调研与价格追踪系统
- **触发条件**：需要研究产品市场价格
- **核心能力**：价格数据采集、趋势分析

### `power-bank-buying-guide`
- **描述**：充电宝选购决策框架
- **触发条件**：用户问"充电宝怎么选""某款值不值得买"
- **核心能力**：10000mAh/20000mAh、自带线、MFi 认证、快充协议、电芯品牌、渠道比价

---

## 🏭 企业知识库与报告

### `enterprise-knowledge-base`
- **描述**：企业内部知识库——制度文件转换+案例管理+安全检索
- **触发条件**：用户说"知识库""制度库""案例库""安全分析"
- **核心能力**：文件转换、案例归档、安全检索

### `industry-report-drafting`
- **描述**：起草结构化行业/监管报告
- **触发条件**：需要写风险分析报告、安全检查报告、工作总结、年度计划
- **核心能力**：历史模板综合、月度数据、规划文档、方法论参考

### `report-generation`
- **描述**：汇报材料标准工作流
- **触发条件**：需要生成政府/国企/电网企业正式汇报材料
- **核心能力**：资料收集→内容起草→多格式交付（MD/DOCX/PPTX）→归档

### `work-report-drafting`
- **描述**：周报月报起草
- **触发条件**：用户说"写周报""周报""公文样式""总结报告""月报"
- **核心能力**：周期总结、格式规范

### `gov-report-writing`
- **描述**：电网企业公文汇报材料写作规范
- **触发条件**：需要向地市局领导汇报的材料
- **核心能力**：Word 排版格式、内容组织原则、措辞要求、责任分工标注

---

## 🔌 YoooClaw 插件技能

### `yoooclaw:notification-monitor`
- **描述**：管理云端手机通知灯效规则和本地通知监控任务
- **触发条件**：设置通知触发灯效、创建/查看/维护通知监控

### `yoooclaw:notification-query`
- **描述**：查询、筛选、汇总本地手机通知原始数据
- **触发条件**：询问最近通知、某 App 或某联系人消息、今天/昨天通知总结

### `yoooclaw:notification-to-memory`
- **描述**：从手机通知数据提取关键信息并增量写入长期记忆
- **触发条件**：要求根据通知更新记忆、沉淀通知为结构化知识文档

### `yoooclaw:recording-entity-extraction`
- **描述**：从本地录音转写或文本文件提取实体
- **触发条件**：要求从文件/录音中提取人名、联系方式、机构、术语

### `yoooclaw:recording-interview`
- **描述**：将本地录音转写整理为结构化采访稿
- **触发条件**：整理采访内容、提取核心观点、梳理采访录音

### `yoooclaw:recording-meeting-minutes`
- **描述**：将本地会议录音转写整理为结构化会议纪要
- **触发条件**：总结会议、整理待办、提取决议

### `yoooclaw:recording-mindmap`
- **描述**：生成 Markdown 思维导图
- **触发条件**：画脑图、整理提纲、梳理内容层级

### `yoooclaw:recording-query`
- **描述**：查询和读取 YoooClaw 本地或手机录音
- **触发条件**：用户说"录音在哪里""有哪些录音""这段录音说了什么"

### `yoooclaw:recording-translation`
- **描述**：翻译本地文本文件或录音转写
- **触发条件**：要求翻译录音、翻译文件、保留时间戳

### `yoooclaw:yoooclaw-faq`
- **描述**：查询 YoooClaw/OpenClaw/C.ONE 使用说明与 FAQ
- **触发条件**：询问套餐权益、设备配对、录音转写、消息通知

### `yoooclaw:yoooclaw-plugin-debug`
- **描述**：排查 YoooClaw Hermes 插件本身故障
- **触发条件**：插件报错、工具/技能不生效、daemon 起不来

### `yoooclaw:yoooclaw-plugin-update`
- **描述**：检查并更新 YoooClaw Hermes 插件
- **触发条件**：询问插件更新、要求升级插件、查看当前版本

### `yoooclaw:yoooclaw-tunnel-debug`
- **描述**：排查手机推送、通知同步、daemon、隧道和网关链路
- **触发条件**：收不到推送、手机连不上、需要检查连接状态

### `yoooclaw:yoooclaw-install-setup`
- **描述**：安装/配置 YoooClaw CLI 或插件
- **触发条件**：初次安装、配置指导

---

## 🍎 Apple 生态

### `apple-notes`
- **描述**：通过 memo CLI 管理 Apple Notes
- **触发条件**：创建、搜索、编辑 Apple Notes
- **核心能力**：memo CLI、笔记管理

### `apple-reminders`
- **描述**：通过 remindctl 管理 Apple Reminders
- **触发条件**：添加、列表、完成提醒事项
- **核心能力**：remindctl CLI、提醒管理

### `findmy`
- **描述**：通过 FindMy.app 追踪 Apple 设备/AirTags
- **触发条件**：需要查找设备位置
- **核心能力**：设备定位、AirTag 追踪

### `imessage`
- **描述**：通过 imsg CLI 发送和接收 iMessages/SMS
- **触发条件**：需要发送短信、iMessage
- **核心能力**：imsg CLI、消息收发

### `macos-computer-use`
- **描述**：后台优先驱动 macOS 桌面
- **触发条件**：需要截图、鼠标控制、键盘输入
- **核心能力**：不 steal focus、背景操作、截图、滚动、拖拽

---

## 🔐 其他/自定义技能

### `adventure-island-mvp`
- **描述**：K12 英语冒险故事 MVP
- **触发条件**：需要为孩子生成英语冒险故事
- **核心能力**：i+1 难度自适应、分支选择、TTS、词库管理

### `cron-scheduled-push`
- **描述**：Hermes cron 定时推送通知
- **触发条件**：需要设置定时提醒、周期通知
- **核心能力**：通道选择、CLI 配置、权限处理

### `hermes-desktop-plugins`
- **描述**：编写桌面应用插件
- **触发条件**：需要添加 UI pane 或命令
- **核心能力**：插件开发、UI 扩展

### `hermes-desktop-setup-trap`
- **描述**：Hermes Desktop 安装陷阱
- **触发条件**：语音功能失效、Setup 引导器问题
- **核心能力**：陷阱识别、修复指南

### `hermes-themes`
- **描述**：编写 Hermes 颜色主题
- **触发条件**：需要自定义界面颜色
- **核心能力**：主题创作、CSS 变量、surface 皮肤

### `hermes-third-party-plugins`
- **描述**：安装、配置和管理第三方 Hermes 插件
- **触发条件**：安装 GitHub 托管插件、集成外部工具
- **核心能力**：插件启停、依赖管理、故障排除

### `html-kanban-dashboard`
- **描述**：构建单文件 HTML 看板/任务面板
- **触发条件**：需要可视化任务看板、Kanban 设计
- **核心能力**：玻璃态 UI、进度环、拖拽、Chart.js 统计、时间轴视图

### `kanban-server-debugging`
- **描述**：单文件 HTML 看板调试
- **触发条件**：空白看板、创建后任务消失、日历/时间轴损坏
- **核心能力**：POST 持久化失败、缓存刷新、跨层验证

### `voice-barge-in-troubleshooting`
- **描述**：Hermes barge-in 不生效排障
- **触发条件**：语音转写失败、麦克风问题
- **核心能力**：sherpa_onnx 损坏、麦克风模式 vs 语音对话模式

### `weekly-memory-cleanup`
- **描述**：每周自动整理 Hermes 记忆文件
- **触发条件**：定期清理过时/重复记忆
- **核心能力**：记忆整理、上限管理、重复消除

### `yuanbao`
- **描述**：Yuanbao（元宝）群聊操作
- **触发条件**：需要 @mention 用户、查询群信息
- **核心能力**：群成员查询、信息检索

---

## 📌 使用提示

1. **触发方式**：当用户需求匹配上述触发条件时，Hermes 会自动加载对应 skill
2. **查看完整内容**：使用 `skill_view(name='技能名')` 加载完整 SKILL.md
3. **搜索技能**：使用 `skills_list(category='分类名')` 按分类查看
4. **技能路径**：所有 skill 位于 `~/.hermes/skills/<技能名>/SKILL.md`

---

*最后更新：2026-08-29*
*共收录 139+ 个技能*
