# Daily Briefing Pipeline - AI Assistant Onboarding Guide

Hello AI! You are assisting with the `daily-briefing-pipeline` project. Before providing solutions or writing code, **YOU MUST READ AND UNDERSTAND THE FOLLOWING ARCHITECTURE AND RULES**.

## 1. Project Architecture (Map-Reduce & Deterministic Flow)
This project is an orchestrated Python workflow, NOT an LLM-driven autonomous loop. We intentionally downgraded the complexity to avoid LLM hallucinations, context truncation, and stability issues.
- **Scraping & Summarizing**: We use `subprocess` to call `openclaw` running the `news-aggregator-skill`.
- **Publishing**: We use a deterministic, stateless Python HTTP client to write strictly formatted Markdown to Feishu (Lark) Docs via chunking.

## 2. Core File Map (Read these first when debugging!)
- `run_daily_briefing.sh`: The single entry point. Sets up the environment and triggers the main Python script.
- `src/pipelines/summarizer.py`: The Main Orchestrator. Handles the Map-Reduce logic by invoking OpenClaw CLI and processing JSON responses.
- `src/utils/feishu_client.py`: The Publisher. Pure HTTP requests to Feishu OpenAPI. Contains strict network isolation configs (`trust_env = False`).
- `src/utils/config_loader.py` & `.env`: Where all API keys, filtering keywords, and internal proxy (e.g., Mihomo transparent proxy) settings live.

## 3. Strict Development Rules (Red Lines)
- **Rule 1: ASK BEFORE MODIFYING.** Never modify code or run file-altering terminal commands without explaining your plan and securing the user's explicit confirmation first.
- **Rule 2: NO LLM IN PUBLISHING.** Keep `feishu_client.py` entirely devoid of LLM integrations. It must remain pure, predictable Python logic.
- **Rule 3: RESPECT NETWORK ISOLATION.** Do not try to bypass the `PROXY_HOST` and `PROXY_PORT`. The environment explicitly ignores system proxy vars to avoid container networking conflicts.
- **Rule 4: NEVER LEAK CREDS.** Do not output passwords, `tenant_access_token`, or Feishu OpenIDs in plain text when printing logs or code logic.
