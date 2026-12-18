from dataclasses import dataclass, field
from typing import Any

from atuguigu.domain.state import DialogueState
from atuguigu.task.action.base import ActionResult
from atuguigu.task.action.register import ActionRegister


@dataclass
class ActionCall:
    action_name:str
    action_kwargs:dict[str,Any]=field(default_factory=dict)

#入口
class ActionRunner:
    #运行中心
    def __init__(self,action_register:ActionRegister):
        self.register:ActionRegister = action_register

    #入口方法
    async def run(self,action_call:ActionCall,state:DialogueState) -> ActionResult:
        #actioncall得到actionname
        action_name=action_call.action_name
        #根据actionname去注册中心里获取action对象
        action_obj=self.register.getAction(action_name)
        #调用action对象的方法实现
        return await action_obj.run(state=state,action_kwargs=action_call.action_kwargs)
