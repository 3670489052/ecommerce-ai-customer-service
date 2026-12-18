#本轮执行的计划校验器
from typing import List

from atuguigu.domain.state import DialogueState
from atuguigu.knowledge.intents import KNOWLEDGE_INTENTS
from atuguigu.plan.turn_plan import TurnPlan, TurnPlanValidationResult, ClarifyReason
from atuguigu.task.command.models import StartFlowCommand, SetSlotsCommand, CancelFlowCommand, ResumeFlowCommand
from atuguigu.task.flow.models import FlowsList


class TurnPlanValidator:
    def validate(self,state: DialogueState,turn_plan:TurnPlan,flows_list: FlowsList) -> TurnPlanValidationResult:
        #1 获取前一步意图识别的轨道
        #列表类型 识别轨道可能有多个
        active_tracks=self._active_tracks(turn_plan)
        #2 如果意图识别内容没有轨道 返回校验失败 和 失败信息
        if not active_tracks:
            return TurnPlanValidationResult(
                valid=False,
                reason=ClarifyReason.MISSING_TRACK
            )
        #3 如果有轨道 判断是否为多个轨道
        #3.1 多个轨道 直接返回校验失败和失败信息
        if len(active_tracks)>1:
            return TurnPlanValidationResult(
                valid=False,
                reason=ClarifyReason.MULTIPLE_TRACKS
            )
        #3/2 只有一个轨道 根据轨道类型 对不同的轨道做进一步校验
        active_track=active_tracks[0]
        #4 task任务流程轨道校验 成功返回ture 失败返回失败信息
        if active_track=="task":
            return self._validate_task_track(turn_plan,flows_list)
        #5 knowledge校验 和 闲聊校验
        if active_track=="knowledge":
            intents = turn_plan.knowledge.intents
            if not intents or not isinstance(intents, list):
                return TurnPlanValidationResult(
                    valid=False,
                    reason=ClarifyReason.MISSING_KNOWLEDGE_INTENT
                )
            for intent_id in intents:
                if not isinstance(intent_id, str) or intent_id not in KNOWLEDGE_INTENTS:
                    return TurnPlanValidationResult(False, ClarifyReason.MISSING_KNOWLEDGE_INTENT)
                required = KNOWLEDGE_INTENTS[intent_id].requires_object
                if required and (state.focused_object is None or state.focused_object.type != required):
                    return TurnPlanValidationResult(False, ClarifyReason.MISSING_FOCUSED_OBJECT)
            return TurnPlanValidationResult(valid=True)
        return TurnPlanValidationResult(valid=True)
    #从turnplan中获取轨道
    def _active_tracks(self, turn_plan:TurnPlan)->List[str]:
        active_track=  []
        if turn_plan.task is not None:
            active_track.append("task")
        if turn_plan.knowledge is not None:
            active_track.append("knowledge")
        if turn_plan.chitchat is not None:
            active_track.append("chitchat")
        return active_track

    #对任务流程意图识别内容 进一步校验
    def _validate_task_track(self, turn_plan:TurnPlan, flows_list: FlowsList)->TurnPlanValidationResult:
        #1 校验turnplan有没有command
        task_turn=turn_plan.task
        if not task_turn.commands:
            return TurnPlanValidationResult(
                valid=False,
                reason=ClarifyReason.MISSING_TASK_COMMANDS
            )

        #2 command的值必须是四个中的某一个
        allowed=(StartFlowCommand,SetSlotsCommand,CancelFlowCommand,ResumeFlowCommand)
        if not all(isinstance(cmd,allowed)for cmd in task_turn.commands):
            return TurnPlanValidationResult(
                valid=False,
                reason=ClarifyReason.INVALID_TASK_COMMANDS
            )


        #3 是否存在多个start流程
        start_flow_cmd=[cmd for cmd in task_turn.commands if isinstance(cmd,StartFlowCommand)]
        if len(start_flow_cmd)>1:
            return TurnPlanValidationResult(
                valid=False,
                reason=ClarifyReason.MULTIPLE_TASK_FLOWS
            )
        # 即使模型给出了系统流程，也要在执行命令前拦截。
        for command in task_turn.commands:
            if not isinstance(command, (StartFlowCommand, ResumeFlowCommand)):
                continue
            if isinstance(command, ResumeFlowCommand) and command.flow is None:
                continue
            flow = flows_list.get_flow_by_id(command.flow)
            if flow is None or flow.id.startswith("system_"):
                return TurnPlanValidationResult(
                    valid=False,
                    reason=ClarifyReason.UNKNOWN_TASK_FLOW
                )

        return TurnPlanValidationResult(
            valid=True
       )
