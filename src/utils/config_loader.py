import os
from dotenv import load_dotenv

# 主动寻找并加载根目录下定义的 .env
load_dotenv()

class Config:
    # 外部依赖服务
    FEISHU_APP_ID = os.getenv("FEISHU_APP_ID")
    FEISHU_APP_SECRET = os.getenv("FEISHU_APP_SECRET")
    TARGET_FEISHU_OPEN_ID = os.getenv("TARGET_FEISHU_OPEN_ID", "ou_xxxxxx")
    
    # 代理配置
    PROXY_HOST = os.getenv("PROXY_HOST", "127.0.0.1")
    PROXY_PORT = os.getenv("PROXY_PORT", "7892")

    # 全局参数与系统硬限制调优
    BATCH_SIZE = int(os.getenv("BATCH_SIZE", 10))
    FEISHU_CHUNK_SIZE = int(os.getenv("FEISHU_CHUNK_SIZE", 2000))
    
    # 抓取内容定向过滤
    FETCH_KEYWORD = os.getenv("FETCH_KEYWORD", "") # 如果非空，则只抓取标题包含该关键字的新闻
    FETCH_SOURCES = os.getenv("FETCH_SOURCES", "all") # 定义要抓取的源，如 "hackernews,weibo,36kr"

    # 路径规划
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
    OUTPUT_DIR = os.path.join(BASE_DIR, "data", "outputs")
    
    @classmethod
    def check_feishu_auth(cls):
        """Phase 4 防呆：若环境内尚未注入凭证，则应给予前端预警或短路"""
        if not cls.FEISHU_APP_ID or not cls.FEISHU_APP_SECRET:
            print("\n⚠️ [CONFIG ERROR] `.env` 文件内未提供 FEISHU_APP_ID 或 FEISHU_APP_SECRET！")
            print("当前飞书业务极有可能无法走通原生鉴权。如果仅测试生成端任务，可忽略；否则请补全凭证后再试。\n")
            return False
        return True