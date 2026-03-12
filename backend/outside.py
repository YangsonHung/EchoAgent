import hashlib
import hmac
import json
import time
import uuid
from datetime import UTC, datetime

import requests

# ===== 使用者在这里修改配置 =====
# EchoAgent 后端地址（包含协议与端口）
BASE_URL = "http://127.0.0.1:9000"
# 平台路由参数，对应 /api/v1/platforms/{platform}
PLATFORM = "wechat"
# 用于调用 debug-credentials 接口的登录账号
USERNAME = "your-email@example.com"
PASSWORD = "your-password"
# 第三方平台侧会话 ID：决定消息归属到哪条会话
REMOTE_CONVERSATION_ID = "wx-conv-1"
CONVERSATION_TITLE = "客户A"
CONTENT = "你好，我想咨询下价格"
# 留空会自动生成，建议默认留空避免重复消息被判重
EVENT_ID: str | None = None
MESSAGE_ID: str | None = None
# ============================


def _login(base_url: str, username: str, password: str) -> str:
    # 先登录拿 Bearer Token，后续请求调试凭据接口需要鉴权
    response = requests.post(
        f"{base_url}/api/v1/auth/jwt/login",
        data={"username": username, "password": password},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def _fetch_webhook_credentials(base_url: str, platform: str, token: str) -> dict[str, str]:
    # 通过调试接口获取 secret、connection_id、webhook_url
    response = requests.get(
        f"{base_url}/api/v1/platforms/{platform}/webhook/debug-credentials",
        headers={"Authorization": f"Bearer {token}"},
        timeout=10,
    )
    response.raise_for_status()
    payload = response.json()
    return {
        "secret": payload["secret"],
        "connection_id": payload["connection_id"],
        "webhook_url": payload["webhook_url"],
    }


def main() -> None:
    # 1) 登录并获取 webhook 调试凭据
    token = _login(BASE_URL, USERNAME, PASSWORD)
    credentials = _fetch_webhook_credentials(BASE_URL, PLATFORM, token)
    # 2) 构造业务消息标识（不传则自动生成，避免重复判重）
    event_id = EVENT_ID or f"evt-{uuid.uuid4().hex[:12]}"
    message_id = MESSAGE_ID or f"msg-{uuid.uuid4().hex[:12]}"

    # 3) 组装 webhook 请求体
    payload = {
        "connection_id": credentials["connection_id"],
        "event_id": event_id,
        "message_id": message_id,
        "remote_conversation_id": REMOTE_CONVERSATION_ID,
        "conversation_title": CONVERSATION_TITLE,
        "content": CONTENT,
        "occurred_at": datetime.now(UTC).isoformat(),
        "raw_payload": {"source": "outside.py"},
    }

    # 4) 生成签名头：sha256=HMAC_SHA256(secret, "{timestamp}.{nonce}."+raw_body)
    timestamp = str(int(time.time()))
    nonce = str(uuid.uuid4())
    body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    signing_payload = f"{timestamp}.{nonce}.".encode() + body
    digest = hmac.new(
        credentials["secret"].encode("utf-8"),
        signing_payload,
        hashlib.sha256,
    ).hexdigest()
    headers = {
        "Content-Type": "application/json",
        "X-Timestamp": timestamp,
        "X-Nonce": nonce,
        "X-Signature": f"sha256={digest}",
    }

    # 5) 发起 webhook 调用并输出结果
    response = requests.post(credentials["webhook_url"], data=body, headers=headers, timeout=10)
    print(response.status_code)
    print(response.text)


if __name__ == "__main__":
    main()
