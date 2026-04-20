#!/bin/bash
set -e

echo "====================================================="
echo "[OpenClaw Pipeline] 每日早报自动化工作流启动"
echo "====================================================="

# 强制清除系统代理，让 Python requests 走 iptables 透明代理（配置见 env）
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy

# 切换到安全解耦的代码库 (使用相对或环境变量路径更佳，此处举例)
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

# 借助 uv 即时拉起业务，隔离基础依赖环境
uv run python3 src/pipelines/generate_daily_briefing_pipeline.py
