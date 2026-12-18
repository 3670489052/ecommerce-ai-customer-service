from typing import Any

from httpx import HTTPError

from atuguigu.domain.state import DialogueState
from atuguigu.task.action.base import Action, ActionResult
from atuguigu.task.action.customer.shared import get_order_status


class ActionLookupOrderStatus(Action):
    name = "action_lookup_order_status"

    async def run(self, state: DialogueState, action_kwargs: dict[str, Any]) -> ActionResult:
        task = state.active_task
        order_number = task.slots.get("order_number") if task else None
        if not order_number:
            return ActionResult(slots_updates={
                "order_status": "无法查询",
                "order_summary": "请提供订单号。",
            })

        try:
            data = await get_order_status(str(order_number))
        except (HTTPError, ValueError):
            return ActionResult(slots_updates={
                "order_status": "暂时无法查询",
                "order_summary": "请稍后再试。",
            })
        if data is None:
            return ActionResult(slots_updates={
                "order_status": "未找到该订单",
                "order_summary": "请核对订单号。",
            })
        return ActionResult(slots_updates={
            "order_status": data["status"],
            "order_summary": data["status_desc"],
        })
