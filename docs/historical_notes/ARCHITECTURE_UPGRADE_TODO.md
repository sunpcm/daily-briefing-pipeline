# 🚀 架构升级与工程化重构计划 (Architecture Upgrade TODO)

本文档基于对当前 `generate_daily_briefing_pipeline.py` 脚本的架构审查结果，梳理了将其转化为“最佳实践”的重构步骤。我们将按以下阶段逐步进行升级开发。

---

## Phase 1: 代码迁移与版本控制收口 (Migration & VCS)
*目标：解决核心业务代码脱离 Git 仓库、难以移植和管理的问题。*

- [x] **1.1. 建立目录规范**：在 `daily-briefing-pipeline/` 下创建标准的源码目录（已从旧有的本地混合架构组解耦，使业务独立）。
- [x] **1.2. 移植核心代码**：彻底将其抽离成独立的服务。
- [x] **1.3. 提交版本控制**：已迁移 `git` 状态。

## Phase 2: 环境与依赖隔离 (Environment & Dependencies)
*目标：解决虚拟环境执行上下文割裂，实现自动化安装依赖。*

- [x] **2.1. 统一虚拟环境**：已引入 `astral-sh/uv` 工具链，在项目根目录快速构建了标准的 `.venv` 隔离环境。
- [x] **2.2. 产出依赖清单**：已生成 `requirements.txt` 作为底层依赖收口。
- [x] **2.3. 提供运行入口**：已编写 `run_daily_briefing.sh` 包装脚本。
  * **[SPOF 红线加固]**：在 Shell 包装器内部首行强行 `unset` 了由环境变量注入的所有 Proxy 参数，强制要求网络流量干净且直连到底层的透明代理上，避免多重代理造成的容器卡死。
  * 使用了 `uv run python` 优雅地替代了人工 `source .venv` 的冗长操作。

## Phase 3: 模块化解耦重构 (Modular Refactoring)
*目标：拆分面条式脚本，提高代码复用性并降低维护成本。*

- [x] **3.1. 剔除脆弱的 Subprocess IPC通信 (高优先级)**：已彻底废弃 `subprocess.run` 截取标准输出，全面改写为 `requests` 原生请求 OpenAPI。从物理层面杜绝了外部 CLI 格式变动引发的 JSON 解析崩溃。
- [x] **3.2. 飞书客户端模块化**：已提取 `src/utils/feishu_client.py`，高度内聚了建档、分块无状态追写和通知能力，并在所有网络 IO 外层接管并落实了透明代理单点故障的网络异常捕获底线。
- [x] **3.3. 增加原子化测试脚本**：已编写 `tests/test_feishu_client.py` 并具备 Mock 假数据注入能力，彻底脱离原有的新闻抓取与大模型上下文，随时可独立验证飞书链路。
- [x] **3.4. 总结引擎模块化**：已提取 `src/pipelines/summarizer.py`，专门封装 Map-Reduce 抓取和推断的逻辑。由于环境无可用 OpenClaw Python SDK，为保证业务连续，使用保留增强异常捕获机制的 `subprocess.run` 维持调用，遇到网络抛锚强制警报透明代理节点故障。
- [x] **3.5. 主流程重写**：将入口脚本 `src/pipelines/generate_daily_briefing_pipeline.py` 退化为干净的声明式路由编排层（Workflow Orchestrator），只剩不足 100 行清晰的逻辑。

## Phase 4: 配置文件分离 (Configuration Management)
*目标：消灭硬编码，实现一套代码多环境运行。*

- [x] **4.1. 提取配置文件**：建立 `.env` 并在其中注入了必须的鉴权申明说明与网络红线提示。
- [x] **4.2. 参数外置**：将代码中写死的飞书目标接收人、循环间隔参数及切片最大尺寸等外置收拢。
- [x] **4.3. 编写配置加载模块**：在代码中封装统一配置加载器 `src/utils/config_loader.py`（依托 `python-dotenv`）。同时飞书客户端已同步改为引入该加载器获取密钥。

## Phase 5: 数据与日志落盘规范 (Data & State Management)
*目标：解决本地兜底文件、日志留痕与网络异常捕获的问题。*

- [x] **5.1. 建立数据存挡目录**：已创建 `data/outputs/` 目录并添加至 `.gitignore`。
- [x] **5.2. 兜底文件时间戳化**：废弃覆盖旧写机制，汇总结果转为写至带时间戳维度的 `outputs/daily_report_YYYY-MM-DD.md`。
- [ ] **5.3. 规范异常捕获与日志留痕**：在所有网络请求库外层包裹统一的 `Try-Catch` 机制。特别警惕底层网络故障（如 `ENOTFOUND`），一旦在此触发阻塞或报错，必须在终端/日志中明确打印告警提示：“请首优检查宿主机透明代理容器状态”。

---
*执行细则提示：升级将是平滑的，在此期间我们将确保持续可用，并在本地反复测试。*

## Phase 6: 第三方技能纯净隔离与跨环境解耦
*目标：归还属于 OpenClaw `news-aggregator-skill` 技能包的原始文件结构，不再污染其环境和上下文，并将核心自研流水线彻底独立。*

- [x] **6.1. 抹除脏数据**：遍历去除了之前残留在第三方目录下的 `.bak` 临时兜底文件与流水线备胎脚本。
- [x] **6.2. 跨环境边界划分**：修改了 `src/pipelines/summarizer.py`，禁止其使用自身的虚拟环境与系统 `sys.executable` 解释器去暴力拉起爬虫脚本；必须强制指向拉取外部插件环境下的 `venv/bin/python3`，防止环境依赖缺失引发的异常。
