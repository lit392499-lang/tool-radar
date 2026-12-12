# Tool Radar · 实用开源与效率工具自动化简报管道

一个**零第三方依赖、低 Token 消耗**的 Python 自动化信息管线：自动采集公开开源与效率工具数据源，通过 SQLite 去重与规则初筛，生成可直接归档/发布自媒体的 **Markdown 简报** 与可交互检索的 **静态网页预览**。

## 为什么这样设计（低 Token 原则）

```text
公开数据源 (GitHub API / Show HN / RSS)
   ↓ [纯 Python 脚本 · 0 Token]
抓取 + SQLite 按 URL 去重 + 热度对数分 & 关键词加权筛选
   ↓ [默认 0 Token / 可选单次批量 LLM]
生成中文亮点摘要 + 自媒体选题切入角度
   ↓ [纯 Python 渲染 · 0 Token]
output/digests/YYYY-MM-DD.md  +  output/site/index.html
```

- **90% 脏活由脚本完成**：采集、去重、排序、排版全部零 Token。
- **可选单次批量 LLM 精编**：只在最后将 Top N 条目合并为**1 次** API 请求，把 Token 成本压到最低。

## 快速开始

### 1. 离线演示（零网络、零 Token，立刻看效果）

```powershell
python run.py --demo
```

运行后查看：
- Markdown 简报：`output/digests/YYYY-MM-DD.md`
- 静态网页预览：双击打开 `output/site/index.html`（支持实时搜索与标签筛选）

### 2. 采集真实公开数据源

```powershell
python run.py
```

### 3. 开启可选 LLM 单次批量精编（兼容 OpenAI / DeepSeek / 通义千问等）

```powershell
$env:LLM_API_KEY="你的API_KEY"
$env:LLM_BASE_URL="https://api.openai.com/v1"
$env:LLM_MODEL="gpt-4o-mini"
python run.py --use-llm
```

### 4. 运行单元测试

```powershell
python -m unittest discover -s tests -v
```

## 目录结构

```text
tool-radar/
├── config/sources.json     # 数据源与关键词权重配置
├── src/
│   ├── models.py           # 数据模型
│   ├── fetchers.py         # GitHub / Show HN / RSS 采集器 + 离线演示数据
│   ├── ranker.py           # 0-Token 规则评分与过滤
│   ├── storage.py          # SQLite 持久化与去重
│   ├── summarizer.py       # 0-Token 规则摘要 & 可选单次批量 LLM 精编
│   ├── renderer.py         # Markdown 与静态 HTML 渲染
│   └── cli.py              # 命令行入口
├── tests/test_pipeline.py  # 单元测试
└── run.py                  # 快捷启动脚本
```

## 后续可扩展方向（按周迭代）

1. **接通飞书/钉钉/企业微信 Webhook**：每天定时推送 Top 5 到手机。
2. **接入 GitHub Actions + GitHub Pages**：零服务器成本自动每日更新在线作品集网站。
3. **增加自定义 RSS 源**：在 `config/sources.json` 里添加你常看的安全/效率博客 RSS。
