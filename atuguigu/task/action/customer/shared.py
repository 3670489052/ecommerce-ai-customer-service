from urllib.parse import quote

from atuguigu.config.config import settings
from atuguigu.infrastructure import http_client

#获取中台的ip地址和端口号信息
## http://127.0.0.1:18081/orders/A20260408002/logistics
def _get_base_url()->str:
    return settings.commerce_api_base_url

async def _get_order_data(order_id: str, resource: str) -> dict | None:
    url = f"{_get_base_url()}/orders/{quote(order_id, safe='')}/{resource}"
    response = await http_client.http_client.get(url)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()["data"]


async def get_order_status(order_id: str) -> dict | None:
    return await _get_order_data(order_id, "status")


async def get_logistics(order_id: str) -> dict | None:
    return await _get_order_data(order_id, "logistics")
