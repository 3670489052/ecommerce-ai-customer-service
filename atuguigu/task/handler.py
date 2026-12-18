#任务流程处理器
from dataclasses import dataclass

from atuguigu.domain.messages import BotMessage
from atuguigu.domain.state import DialogueState
from atuguigu.task.action.runner import ActionRunner
from atuguigu.task.command.process import CommandProcessor
from atuguigu.task.flow.executor import FlowExecutor
from atuguigu.task.flow.models import FlowsList
from atuguigu.task.command.models import Command
from typing import List
class TaskHandler:
    def __init__(self,flow:FlowsList,processor:CommandProcessor,flow_executor:FlowExecutor,action_runner:ActionRunner):
        self.flow=flow
        self.processor=processor
        self.flow_executor=flow_executor
        self.action_runner=action_runner


    async def handle(self,state:DialogueState,commands:list[Command])->List[BotMessage]:
        #1 CommandProcessor把意图识别返回给command识别 将相关的数据更新到state中
        self.processor.run(commands=commands,state=state,flows=self.flow)
        #2 FlowExecutor根据state更新的数据 推进任务流程
        #根据前一步流程id 找到具体steps 执行多个step
        #执行step时 遇到类型时action的时候 要调用actionrunner 方法 执行action
        message=await self.flow_executor.run_task(state=state,commands=commands,flow=self.flow,action_runner=self.action_runner)
        #3 把第二步处理之后的结果返回
        return message