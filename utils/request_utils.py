"""请求相关的小工具。"""

from __future__ import annotations

from typing import Optional

from fastapi import Request


def get_client_ip(request: Request) -> str:
    """获取客户端 IP。

    生产环境由 Nginx 反向代理，优先读取代理写入的转发头；直连时回退到
    ``request.client.host``。只取第一个地址，避免伪造链过长。
    """
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first = forwarded.split(",")[0].strip()
        if first:
            return first[:64]

    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()[:64]

    client: Optional[object] = request.client
    if client is not None:
        return str(getattr(client, "host", "unknown"))[:64]
    return "unknown"
