from typing import Any
from dataclasses import dataclass
from atuguigu.task.action.base import Action
class ActionRegister:
    #注册中心
    def __init__(self):
        self.actions:dict[str,Any] = {}
    #注册
    def registerAction(self,action:Action):
        self.actions[action.name] = action

    #根据action名称获取action对象
    def getAction(self,name:str)->Action:
        if name not in self.actions:
            raise ValueError(f"action {name} not registered")
        return self.actions[name]
