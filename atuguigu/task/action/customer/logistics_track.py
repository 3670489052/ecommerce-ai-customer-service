from atuguigu.domain.state import DialogueState
from atuguigu.task.action.base import Action, ActionResult
from typing import Any

from atuguigu.task.action.customer.shared import get_logistics


#自定义action 根据订单id查询物流信息
class ActionLogistics(Action):
    name = "action_lookup_logistics"
    async def run(self,state:DialogueState,action_kwargs:dict[str,Any])->ActionResult:
        #获取订单id
        order_id = state.active_task.slots.get("order_number")
        #判断
        if order_id is None:
            return ActionResult()
        #调用方法查询物流信息
        logistics_data=await get_logistics(order_id)
        #判断
        if logistics_data is None:
            return ActionResult(
                slots_updates={
                "logistics_company":"未查询到物流信息",
                "tracking_number":"未知",
                "logistics_status":"暂无物流信息",}
            )
        return ActionResult(
            slots_updates={
                "logistics_company": logistics_data["logistics_company"],
                "tracking_number": logistics_data["tracking_number"],
                "logistics_status": logistics_data["status"], }
        )
