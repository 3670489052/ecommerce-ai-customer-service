from app.domain.messages import BotMessage
from app.domain.state import DialogueState
from app.task.action.base import Action, ActionResult
from typing import Any
#action_listen 等待输入
class ActionListen(Action):
    name="action_listen"
    async def run(self,state:DialogueState,action_kwargs:dict[str,Any])->ActionResult:
        pass
