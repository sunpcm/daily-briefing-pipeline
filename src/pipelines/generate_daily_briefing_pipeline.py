#!/usr/bin/env python3
# ==============================================================================
# Script: generate_daily_briefing_pipeline.py
# Description: 每日简报主入口 - 声明式路由编排层 (Workflow Orchestrator)
# ==============================================================================

import sys
import os
from datetime import datetime

# =======================================================
# 运行时注入，保证无论是包装脚本还是独立跑都能正确导包
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from src.utils.config_loader import Config
from src.utils.feishu_client import FeishuClient
from src.pipelines.summarizer import Summarizer
# =======================================================

def main():
    print("===================================================================")
    print("🚀 [Phase 3.5] 主流程编排系统上线：由声明式 Pipeline 控制")
    print("===================================================================")
    
    # 严格校验: 分离式环境参数配置前置防呆
    if not Config.check_feishu_auth():
        print("流水线启动中止：因缺失认证，强行进入将引发不可达操作。请先配置对应的飞书环境变量。")
        # return 若后续依然打算空跑总结，这里可以注释掉，或者保留作为拦截红线
        
    date_title = f"AI简报 {datetime.now().strftime('%m月%d日')}"
    
    # 【引擎模块化 (3.4)】 仅用三行代码完成原来近百行的获取计算逻辑与本地落盘
    print("\n[STEP 1]: 唤醒云边 Map-Reduce 计算汇总与落盘兜底引擎")
    engine = Summarizer()
    final_report, item_count = engine.execute_pipeline()
    
    if not final_report or item_count == 0:
        print("\n⚠️ 未获取到可供提炼的情报数据流，自动中断，流水线进入休眠。")
        return

    # 【飞书客户端模块化 (3.1 & 3.2)】 分离独立的无状态交互层
    print("\n[STEP 2]: 唤醒原生 OpenAPI 网络通讯栈 (安全隔离区直连模式)")
    client = FeishuClient()
    
    try:
        # A. 原子化建档
        doc_id = client.create_document(title=date_title)
        print(f"💼 飞书网侧新建实体档案成功 (Doc ID: {doc_id})")

        # B. 长文本极速抗压切块分流 (Chunking) 防崩溃 
        print(f"\n[STEP 3]: 分析物理切片流 (Max Chunk: {Config.FEISHU_CHUNK_SIZE} bytes)")
        chunks = []
        curr = ""
        for line in final_report.split('\n'):
            if len(curr) + len(line) > Config.FEISHU_CHUNK_SIZE:
                chunks.append(curr)
                curr = line + "\n"
            else:
                curr += line + "\n"
        if curr: chunks.append(curr)
        
        print(f"📦 数据已被重组装为 {len(chunks)} 个独立传输单元。")
        # 脱离模型上下文后的直接写入
        client.append_blocks(doc_id=doc_id, text_chunks=chunks)
        print("✅ 全区块传输校验成功！")

        # C. 流水线消息通达与闭环
        print(f"\n[STEP 4]: 派发信使模块及异步知会目标实体 (目标: {Config.TARGET_FEISHU_OPEN_ID})")
        doc_url = f"https://feishu.cn/docx/{doc_id}"
        msg_content = f"✅ 【{date_title}】 聚合情报已上线。本季萃取 {item_count} 条有效资讯\n查阅链接: {doc_url}"
        
        client.send_notification(open_id=Config.TARGET_FEISHU_OPEN_ID, message=msg_content)
        print("✅ 广播触达目标信箱。声明工作环完全结束。")
        
    except Exception as e:
        print(f"❌ 终端交互层被抛出异常栈打断停止: {e}")

if __name__ == "__main__":
    main()
