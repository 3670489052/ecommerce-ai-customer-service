
"""
未来调用中台接口查询订单数据、商品数据...

"""
import asyncio
from urllib.parse import urlsplit

from httpx import AsyncClient
from atuguigu.config.config import settings

http_client: AsyncClient | None = None  # 全局变量


def init_http_client():
    global http_client
    host = urlsplit(settings.commerce_api_base_url).hostname
    http_client = AsyncClient(timeout=10.0, trust_env=host not in {"127.0.0.1", "localhost", "::1"})


async def close_http_client():
    await http_client.aclose()


async def main():
    # 1. 初始化http_client
    init_http_client()

    response = await http_client.get(url="http://127.0.0.1:18081/users/u1001/orders")
    print(response.json())


if __name__ == '__main__':
    asyncio.run(main())
