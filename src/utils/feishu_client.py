import os
import json
import requests
from typing import List, Optional
from src.utils.config_loader import Config

class FeishuClient:
    def __init__(self, app_id: str = None, app_secret: str = None):
        """
        初始化飞书原生 OpenAPI 客户端。此实现彻底剥离了对大模型 CLI 的 IPC 依赖。
        所有数据和指令确定性下发，天然具备无状态的“隔离性”，不会造成不可控的幻觉。
        """
        self.app_id = app_id or Config.FEISHU_APP_ID
        self.app_secret = app_secret or Config.FEISHU_APP_SECRET
        self.tenant_access_token = None
        
        # 【网络红线约束】
        # 避免受主机中 HTTP_PROXY 等环境变量影响，严格禁止请求外发到非预期的节点。
        # 此处强制让 requests 不信任系统环境变量，以实现直连底层的透明代理（配置于 env 中）。
        self._session = requests.Session()
        self._session.trust_env = False

    def _request(self, method: str, url: str, **kwargs):
        """内部请求拦截器，实施严格的异常捕获与红线告警"""
        try:
            response = self._session.request(method, url, **kwargs)
            # 即使 HTTP 非 200/300，也尝试获取内部错误文本协助调试
            if response.status_code >= 400:
                print(f"[FeishuClient Warning] HTTP {response.status_code}: {response.text}")
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            # 强制打印底座红线排错信息
            print(f"\n🚨 [Network Error] 请首优检查宿主机透明代理容器状态 ({Config.PROXY_HOST}:{Config.PROXY_PORT}) 🚨")
            print(f"Network Exception Detail: {e}\n")
            raise RuntimeError(f"飞书 API 网络请求熔断，工作流已终止: {e}")

    def _get_tenant_access_token(self) -> str:
        """获取企业自建应用的授权 Token"""
        if self.tenant_access_token:
            return self.tenant_access_token
            
        if not self.app_id or not self.app_secret:
            raise ValueError("[Feishu Auth] 未找到 FEISHU_APP_ID 或 FEISHU_APP_SECRET 凭证！无法发信！")
            
        url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
        payload = {
            "app_id": self.app_id,
            "app_secret": self.app_secret
        }
        res = self._request("POST", url, json=payload)
        from_feishu = res.get("tenant_access_token")
        if not from_feishu:
            raise RuntimeError(f"换取凭证失败: {res}")
            
        self.tenant_access_token = from_feishu
        return self.tenant_access_token

    def _get_headers(self) -> dict:
        token = self._get_tenant_access_token()
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8"
        }

    def create_document(self, title: str, folder_token: str = "") -> str:
        """
        调用原生开放接口创建新版 Docx 文档。
        无需生成专门的瞬时 session_id，因为不经过大模型，绝无状态/上下污染风险！
        """
        url = "https://open.feishu.cn/open-apis/docx/v1/documents"
        payload = {"title": title}
        if folder_token:
            payload["folder_token"] = folder_token
            
        data = self._request("POST", url, json=payload, headers=self._get_headers())
        if data.get("code") != 0:
            raise RuntimeError(f"创建文档失败: {data}")
            
        return data["data"]["document"]["document_id"]

    def append_blocks(self, document_id: str, text_chunks: List[str], session_id: Optional[str] = None):
        """
        循环分块追加写入 (Chunking Write)。
        - text_chunks: 已被上游按照 2000 字符强制切片好的 Markdown 片段列表。
        - session_id: 预留用于向后兼容，但因底层升级为原生 OpenAPI，此防污染措施已由更极端的隔离(舍弃大模型介入)所代替。
        """
        # 注意：在飞书 Docx API 中，根文档页面的 block_id 与 document_id 相同
        url = f"https://open.feishu.cn/open-apis/docx/v1/documents/{document_id}/blocks/{document_id}/children"
        
        for index, chunk in enumerate(text_chunks):
            # 将粗粒度的 Markdown 长文本包装进 Text Block 中，按序投递
            payload = {
                "children": [
                    {
                        "block_type": 2, # Text
                        "text": {
                            "elements": [
                                {"text_run": {"content": chunk}}
                            ]
                        }
                    }
                ]
            }
            
            msg = f"  -> 正在将原生切片传递至飞书服务器 (块 {index+1}/{len(text_chunks)})"
            if session_id:
                msg += f" [兼容标识: {session_id}]"
            print(msg)
            
            data = self._request("POST", url, json=payload, headers=self._get_headers())
            if data.get("code") != 0:
                print(f"❌ 警告: 块 {index+1} 写入遇到错误 -> {data}")

    def send_notification(self, open_id: str, message: str) -> str:
        """
        原生调用飞书消息推送，避免让大模型在发信时胡说八道或者产生格式不稳定的 Markdown。
        """
        url = "https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=open_id"
        payload = {
            "receive_id": open_id,
            "msg_type": "text",
            "content": json.dumps({"text": message})
        }
        data = self._request("POST", url, json=payload, headers=self._get_headers())
        if data.get("code") != 0:
            raise RuntimeError(f"发送消息通知失败: {data}")
            
        return data.get("data", {}).get("message_id")
