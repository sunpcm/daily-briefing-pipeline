#!/usr/bin/env python3
# ==============================================================================
# Script: test_feishu_client.py
# Description: 原子化环境隔离测试 - 飞书原生 OpenAPI 建档与写入功能
# ==============================================================================

import os
import sys

# 注入上级包目录以解析 src 模块
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.utils.feishu_client import FeishuClient

def main():
    print("==========================================================")
    print("🚀 [Phase 3] 飞书客户端剥离与 OpenAPI IPC 测试套件初始化")
    print("==========================================================")
    
    # 【依赖项防呆提示】如果不配置将无法测试
    if not os.getenv("FEISHU_APP_ID") or not os.getenv("FEISHU_APP_SECRET"):
        print("\n⚠️ [SKIP] 环境中尚未检出 FEISHU_APP_ID 和 FEISHU_APP_SECRET！")
        print("因为我们彻底废弃了 openclaw agent（大模型代打）的模糊鉴权，改用内存调用，本单测将在缺少凭证时安全跳过。")
        print("请在 Phase 4 中补充 `.env` 凭据后再次执行 `uv run python tests/test_feishu_client.py`！")
        return

    # 实例化无会话污染的客户端
    client = FeishuClient()
    
    # >>>>> 1. 验证飞书文档创建 <<<<<
    print("\n[1/3] 验证飞书独立建档能力...")
    try:
        doc_title = "Daily Briefing - 原子化无上下文调用测试"
        doc_id = client.create_document(doc_title)
        print(f"✅文档生成完毕! (document_id: {doc_id})")
    except Exception as e:
        print(f"❌建档单测失败: {e}")
        sys.exit(1)

    # >>>>> 2. 验证脱离大模型的 Chunking 分块长文写入 <<<<<
    print("\n[2/3] 验证 OpenAPI 原生防污染的分块文本写入 (Chunking)...")
    try:
        # Mock 段落：超大规模的废话，刻意写超过极限的数据以模拟 3 万字的简报
        chunk_content = "【这是一个极长的测试切片块，用于测试 IPC 剥离后是否发生 OOM 并引发网络拥堵】。 " * 100
        
        chunks_to_write = [
            f"# 测试第一大块: \n\n {chunk_content}",
            f"# 测试第二大块: \n\n {chunk_content}",
            f"# 测试第三大块: \n\n {chunk_content}"
        ]
        
        # 不再需要分配冗余复杂的 feishu-write-xxx session ID，因为根本就不连大模型了！
        client.append_blocks(doc_id=doc_id, text_chunks=chunks_to_write, session_id="Mock-API-Test-1")
        print("✅长文抗污染追发模块全部压测完成！")
    except Exception as e:
        print(f"❌长文本防污染压测失败: {e}")
        sys.exit(1)

    # >>>>> 3. 验证独立消息送达能力 <<<<<
    print("\n[3/3] 验证独立通知模块的下发 (基于 open_id)...")
    try:
        target_open_id = os.getenv("TEST_OU_ID", "ou_xxxxxx")
        fake_url = f"https://feishu.cn/docx/{doc_id}"
        fake_msg = f"[原子测试 - 隔离环境] IPC 隔离重构已跑通，飞书 OpenAPI 天然无状态无幻觉，点此浏览压测长文：{fake_url}"
        
        message_id = client.send_notification(open_id=target_open_id, message=fake_msg)
        print(f"✅群发探针下送成功！(message_id: {message_id})")
    except Exception as e:
        print(f"❌异步群组推送压测失败: {e}")
        sys.exit(1)
        
    print("\n🎉 相对于老旧面条脚本的“纯 AI 分段输出”隐患，现在我们实现了物理隔绝的大体积长文高稳定传送！")

if __name__ == "__main__":
    main()
