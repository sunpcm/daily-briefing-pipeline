import sys
import os
import json
import subprocess
from datetime import datetime
from src.utils.config_loader import Config

class Summarizer:
    """新闻拉取与 OpenClaw Map-Reduce 分析汇总引擎"""
    def __init__(self):
        self.date_str = datetime.now().strftime("%Y-%m-%d")
        os.makedirs(Config.OUTPUT_DIR, exist_ok=True)
        
        # [Phase 6: 第三方技能跨环境解耦] 
        # 我们不再假设底层爬虫属于本架构的 Python 环境，而是将其视为外部服务。
        # 强行指向第三方 OpenClaw 技能的独立运行环境与入口，避免由于我们使用的 uv 
        # 与其自带的 Playwright、BeautifulSoup 等库发生环境碰撞。
        self.external_skill_dir = os.path.expanduser("~/.openclaw/workspace/skills/news-aggregator-skill")
        self.fetch_cmd_path = os.path.join(self.external_skill_dir, "scripts", "fetch_news.py")
        self.external_python_exe = os.path.join(self.external_skill_dir, "venv", "bin", "python3")
        
    def _run_openclaw_infer(self, prompt_text: str) -> str:
        """
        调用 OpenClaw 推理引擎。
        【架构妥协声明】：鉴于当前 OpenClaw 尚未暴露出完整的 Python Native SDK 或 API client，
        为了最小程度改变底层模型控制底座，暂时保留唯一的 subprocess.run 调用。
        一旦有 Python Package (如 `from openclaw import Client`) 必须第一时间剔除该封装。
        针对脆弱的 IPC，此处强制添加防暴雷断路器与红线探查。
        """
        try:
            res = subprocess.run(
                ["openclaw", "infer", "model", "run", "--json", "--prompt", prompt_text],
                capture_output=True, text=True, check=True
            )
            out_str = res.stdout.strip()
            idx = out_str.find('{')
            if idx == -1: return "⚠️ 模型响应未附带任何可解析格式"
            return json.loads(out_str[idx:])["outputs"][0].get("text", "")
        except subprocess.CalledProcessError as e:
            # 【网络红线限制】：在模型发生网络阻塞或 50X 崩溃等环境问题时，强力指向透明代理。
            print("\n🚨 [Network Error] OpenClaw 指令运行断联！请首优检查宿主机透明代理容器状态 🚨")
            print(f"Exception Detail: STDERR - {e.stderr}\n")
            return "模型底层崩溃"
        except Exception as e:
             print(f"🚨 模型外部调用故障: {e}")
             return "通信异常"
             
    def fetch_today_news(self) -> list:
        print(f"[{self.date_str}] 发起新闻爬取与数据探针引擎...", flush=True)
        if not os.path.exists(self.fetch_cmd_path):
            print(f"❌ 警告: 不能找寻到 fetch_news.py (Checked path: {self.fetch_cmd_path})")
            return []
            
        try:
            # 必须使用第三方技能独立自带的 venv (sys.executable 会导致爬虫因缺失包而崩溃)
            cmd = [self.external_python_exe, self.fetch_cmd_path, "--no-save"]
            
            # [新特性] 注入配置端的关键字和来源过滤
            if Config.FETCH_SOURCES and Config.FETCH_SOURCES != "all":
                cmd.extend(["--source", Config.FETCH_SOURCES])
            if Config.FETCH_KEYWORD:
                cmd.extend(["--keyword", Config.FETCH_KEYWORD])

            res = subprocess.run(cmd, capture_output=True, text=True, check=True)
            stdout = res.stdout.strip()
            arr_idx = stdout.find('[')
            if arr_idx == -1: return []
            
            raw_news = json.loads(stdout[arr_idx:])
            # 业务去重：单个 source 防过载过滤 (控制<5条) 
            source_acc, final_news = {}, []
            for item in raw_news:
               src = item.get('source', '未知')
               source_acc[src] = source_acc.get(src, 0) + 1
               if source_acc[src] <= 5: final_news.append(item)
               
            return final_news
        except Exception as e:
            print(f"❌ 抓取任务失败与中断: {e}")
            return []

    def execute_pipeline(self) -> tuple[str, int]:
        news_items = self.fetch_today_news()
        num_items = len(news_items)
        if num_items == 0:
            return "", 0
            
        print(f"💼 分析管道拾取到 {num_items} 条情报，进入分块总结模式 (Batch Size: {Config.BATCH_SIZE})...")
        summaries = []
        for i in range(0, num_items, Config.BATCH_SIZE):
            batch = news_items[i:i+Config.BATCH_SIZE]
            print(f"  -> 分析运算执行中: {i+1} 至 {i+len(batch)} 项数据点...")
            prompt = "请作为专业的 AI 科技主编，总结以下资讯至高维的 Markdown 列阵：\n"
            prompt += "法则：\n1. 每条抽取一个超级标语和一两句极致核心\n2. 标题必须有原文 URL 加挂 `[标题](URL)`\n3. 不准用废话或打招呼，直呈成果\n\n"
            for idx, item in enumerate(batch):
                prompt += f"新坐标 {idx+1}:\n- 核心: {item.get('title')}\n- 链接: {item.get('url')}\n- 详情: {item.get('summary', '缺')}\n---\n"
                
            summaries.append(self._run_openclaw_infer(prompt))
            
        print("🔗 聚合计算执行完毕。生成最终宏观报表，沉淀兜底留痕数据 (Local Fallback)...")
        final_doc = f"# {self.date_str} AI 宏观聚合态势\n\n> 经 Map-Reduce 防崩引擎筛选，总收录 {num_items} 条有效热点：\n\n"
        final_doc += "\n\n".join(summaries)
        final_doc += "\n\n*-- Generated & Routed by Clawbot Phase3 Architecture --*"
        
        # [Phase 5] 时间戳归档式兜底
        ts_filename = os.path.join(Config.OUTPUT_DIR, f"daily_report_{self.date_str}.md")
        with open(ts_filename, "w", encoding="utf-8") as f:
            f.write(final_doc)
            
        print(f"📜 兜底报告成功归档至安全屋: {ts_filename}")
        return final_doc, num_items
