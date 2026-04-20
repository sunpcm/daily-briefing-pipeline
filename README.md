# 📰 AI 早报聚合与分发流水线 (Daily Briefing Pipeline)

基于 Map-Reduce 架构定制定向新闻摘要及自动化分发工作流。本项目最初由纯大模型 Agent (Prompt 驱动) 演进而来，通过工程化的 Python 脚本进行严格流程编排，彻底解决了大模型处理海量资讯时出现的“输出截断”、“上下文污染”和“幻觉漏数据”等致命问题。

## 💡 特性

* **高稳定分发**：彻底剥离 LLM 进行飞书文档排版的逻辑，使用纯 Python + 原生 飞书 OpenAPI 进行无状态 Chunking (切块) 追写，支撑数万字长文安全落地。
* **原生防幻觉**：将大模型限制在纯粹的“左脑”文本翻译和归纳场景中，而“控制流”交还给经典编程。
* **透明代理支持**：内置完善的本地环境隔离和内网透明代理（如 mihomo）安全通信支持及断联阻断机制。
* **本地静态兜底**：任何网络波动不会损失 AI 算力，一切总结结果即时落盘留档。

---

## 🛠 关于外部平台与 OpenClaw 的依赖关系说明

如果你打算 Clone 此项目并运行，请注意**本脚本并不开箱即用，它强依赖于你本地环境的 OpenClaw 基础设施**。

具体依赖边界如下：
1. **资讯抓取与 AI 摘要推断（依赖 OpenClaw）**: 流水线本身**不包含**爬虫代码和与 OpenAI/Anthropic 交互的 SDK。`src/pipelines/summarizer.py` 会在底层通过 `subprocess` 调用宿主机的 **OpenClaw CLI**，并请求执行系统内置的 `news-aggregator-skill` 技能进行 Map-Reduce 离线分析。
2. **飞书分发与排版（不依赖 OpenClaw）**: 飞书的消息投递、建档和长文追加已经**彻底脱离了大模型工具调用**。由 `src/utils/feishu_client.py` 使用标准 HTTP Requests 直连飞书 OpenAPI。

综上，为了让本项目跑通，你的宿主机必须具备：
* ✅ 已全局安装或可调用的 [OpenClaw CLI] 框架。
* ✅ OpenClaw 环境下已经配置并注册了早报能力组件（即 `news-aggregator-skill`）。

---

## 🚀 快速上手 (Quick Run)

### 1. 环境准备

推荐使用 [uv](#) 作为 Python 的包管理器与执行器（你也可以降级使用标准 `venv`）：

```bash
git clone <your-repo-url>/daily-briefing-pipeline.git
cd daily-briefing-pipeline

# 使用 uv 创建隔离环境并拉取依赖（如 requests, python-dotenv 等）
uv venv
uv pip install -r requirements.txt
```

### 2. 参数配置

基于环境模板文件生成专属配置：

```bash
cp .env.template .env
```

打开 `.env` 文件并填入必要的凭证：

```ini
# [必填] 飞书自建应用的 App 凭据
FEISHU_APP_ID=cli_xxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxxx

# [必填] 飞书推送的接收人 OpenID 标识
TARGET_FEISHU_OPEN_ID=ou_xxxxxx

# [可选] 宿主机的透明代理指向 (如果你没用透明代理可清空或保持默认)
PROXY_HOST=127.0.0.1
PROXY_PORT=7892

# [可选] 内容过滤与定向抓取配置
FETCH_SOURCES=hackernews,github,huggingface,36kr
FETCH_KEYWORD=AI
```

### 3. 一键运行

使用根目录的包装器脚本一键唤起每日工作流：

```bash
./run_daily_briefing.sh
```

*(该脚本将自动清空所有可能引发代理冲突的 `HTTP_PROXY` 系统环境变量，并使用隔离环境通过透明代理发出所有 HTTP 请求)*

### 4. 定时任务 (Cron) 部署

为了实现每天早上 9 点准时推送，我们推荐使用 Linux 宿主机的 Cron 服务，以避免让 Agent 持续运行产生的上下文污染和不稳定性。

使用以下命令将其加入当前用户的 crontab：

```bash
(crontab -l 2>/dev/null; echo "0 9 * * * cd /home/niu/code/daily-briefing-pipeline && ./run_daily_briefing.sh >> /home/niu/code/daily-briefing-pipeline/data/outputs/cron.log 2>&1") | crontab -
```

---

## 📚 进阶阅读与文档支持

* **开发与协同指南**：查阅 [DEVELOPER_ONBOARDING_GUIDE.md](DEVELOPER_ONBOARDING_GUIDE.md) 了解代码结构与日常排错指南。
* **架构演进史**：如果你对为何我们要将“AI 驱动”降级退化成“工程代码编排”的踩坑血板史感兴趣，请参阅 [docs/historical_notes/](docs/historical_notes/) 目录下的归档心得。