# 知穹阅枢 · Knowlens

**非技术背景 AI 从业者的 RAG 增强个人学习助手。** 不需要写一行代码——拖拽上传文档即可问答，AI 自动出题测评掌握度，五级知识追踪让你看见自己的成长。

---

## 这是什么

一个本地运行的 AI 学习工具。把 PDF、PPTX、DOCX、Markdown、图片扔进去，AI 帮你读懂、记住、考你、追踪你的掌握度。所有数据存在你本地，不上传任何第三方（LLM API 调用除外）。

**跟 ChatGPT 上传文件有什么不同？** ChatGPT 不会记住你三天前学过什么。Knowlens 会——每次对话后自动提取知识点，构建你的个人知识图谱，下次问答时 AI 知道你已经掌握了什么、哪里还薄弱。

## 功能

| 模块 | 做什么 |
|------|--------|
| **AI 对话** | RAG 语义检索 + SSE 流式输出，回答有来源可溯源 |
| **资料库** | 多格式文档上传（PDF/PPTX/DOCX/MD/TXT/图片），自动解析分块向量化 |
| **多模态** | PPTX 内嵌图片自动提取，视觉模型分析后图文混排融入对话 |
| **AI 测评** | 基于已学内容自动出题（单选/判断/简答），LLM 评判 + 本地规则兜底 |
| **进度追踪** | 五级掌握度（L0-L4）+ 90 天学习热力图 + ECharts 环形图 |
| **学习报告** | 一键生成周报（Markdown），AI 总结亮点、薄弱点、下周计划 |
| **资讯聚合** | 14 个预制 RSS 源（机器之心、量子位、ArXiv、Hacker News 等），批量抓取后 LLM 自动生成主题聚类综合报告 |
| **多模型切换** | 设置页面热切换 LLM Provider（DeepSeek / 通义千问 / 智谱 GLM），API Key 掩码管理 |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

编辑 `.env` 文件（从 `.env.example` 复制）：

```env
LLM_API_KEY=你的DeepSeek_API_Key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

### 3. 启动

**Windows：** 双击 `start.bat`

**命令行：**
```bash
python backend/app.py
```

浏览器访问 `http://127.0.0.1:5000`，注册账号即可使用。

## 技术栈

| 层 | 技术 |
|------|------|
| 后端 | Python Flask 3.1（Blueprint 模块化） |
| LLM | 多 Provider 架构（DeepSeek / 通义千问 / 智谱 GLM-4.6V），OpenAI SDK 统一调用 |
| 向量库 | ChromaDB（余弦语义检索） |
| Embedding | 阿里百炼 text-embedding-v4 / 本地 all-MiniLM-L6-v2 |
| 数据库 | SQLite（WAL 模式，14 张表，外键约束） |
| 文档解析 | PyMuPDF / python-pptx / python-docx / 递归语义分块 |
| 资讯采集 | BeautifulSoup + feedparser |
| 认证 | PyJWT（HS256，7 天过期） |
| 前端 | 原生 HTML/CSS/JS（零框架 SPA，Hash 路由，ES Module 按需加载） |
| 可视化 | ECharts 5.5（环形图、热力图） |
| 渲染 | Mermaid（图表）、highlight.js（代码）、KaTeX（数学公式） |

## 架构

```
浏览器 (SPA)
  │
  ├── /api/auth/*          → JWT 注册/登录
  ├── /api/documents/*     → 文档上传 + 多模态图片分析
  ├── /api/conversations/* → RAG + SSE 流式对话
  ├── /api/assessments/*   → AI 出题 + 自动评判
  ├── /api/progress/*      → 五级掌握度 + 热力图
  ├── /api/reports/*       → 周报生成/下载
  ├── /api/news/*          → 资讯抓取 + 流式综合报告
  ├── /api/models/*        → 模型热切换
  └── /api/settings/*      → Provider / API Key 管理
         │
         ▼
   Flask (backend/app.py)
         │
  ┌──────┼──────┐
  ▼      ▼      ▼
SQLite  ChromaDB  外部 LLM API
(14表)  (向量)   ├─ DeepSeek V4 Flash
                ├─ 通义千问
                └─ 智谱 GLM-4.6V (多模态)
```

## 目录结构

```
├── backend/
│   ├── app.py                 # Flask 入口
│   ├── routes/                # 6 个 Blueprint 路由模块
│   ├── services/              # LLM / 文档 / 向量 / 报告 / 资讯 服务
│   ├── models/database.py     # 14 张表 DDL + 9 个 DAO
│   ├── middleware/auth.py     # JWT 认证装饰器
│   └── migrations/            # SQL 迁移脚本
├── frontend/
│   ├── index.html             # SPA 入口
│   ├── css/                   # 暖色杂志风样式
│   └── js/
│       ├── app.js             # Hash 路由
│       ├── api.js             # HTTP + SSE 封装
│       └── pages/             # 7 个功能页面
├── data/                      # 运行数据（gitignore）
├── requirements.txt
├── config.py
└── start.bat
```

## 五级掌握度体系

| 等级 | 颜色 | 条件 |
|------|------|------|
| L0 未接触 | 灰 | 0 次测评 |
| L1 入门 | 琥珀 | ≥1 次测评，≥60 分 |
| L2 熟悉 | 蓝 | ≥2 次测评，≥80 分 |
| L3 精通 | 绿 | ≥3 次测评，≥90 分 |
| L4 专家 | 紫 | ≥3 次测评，≥90 分 |

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `LLM_API_KEY` | 文本模型 API Key | 必填 |
| `LLM_BASE_URL` | 文本模型地址 | `https://api.deepseek.com` |
| `LLM_MODEL` | 文本模型名 | `deepseek-chat` |
| `MODEL_PROVIDERS` | 多 Provider JSON 配置 | `[]` |
| `FLASK_PORT` | 监听端口 | `5000` |
| `JWT_SECRET` | JWT 签名密钥 | 生产环境请修改 |
| `CHUNK_SIZE` | 文本分块大小 | `500` |
| `CHUNK_OVERLAP` | 分块重叠量 | `50` |

详见 `.env.example`。
