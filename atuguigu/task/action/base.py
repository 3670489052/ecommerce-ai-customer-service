#存放action基类
from abc import abstractmethod, ABC
from dataclasses import dataclass, field

from atuguigu.domain.messages import BotMessage
from atuguigu.domain.state import DialogueState
from typing import Any


@dataclass
class ActionResult:
    messages:list[BotMessage]=field(default_factory=list)
    slots_updates:dict[str,Any]=field(default_factory=dict)

class Action(ABC):
    name: str


    @abstractmethod
    async def run(
        self,
        state: DialogueState,
        action_kwargs: dict[str, Any],
        ) -> ActionResult:
            pass

