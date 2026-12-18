from atuguigu.domain.messages import BotMessage
from atuguigu.domain.state import DialogueState
from atuguigu.task.action.base import Action, ActionResult
from typing import Any
#action_listen 等待输入
class ActionListen(Action):
    name="action_listen"
    async def run(self,state:DialogueState,action_kwargs:dict[str,Any])->ActionResult:
        pass
