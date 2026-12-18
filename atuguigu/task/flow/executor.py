from dataclasses import asdict

from atuguigu.domain.contexts import CollectSystemContext
from atuguigu.domain.messages import BotMessage
from atuguigu.domain.state import DialogueState
from atuguigu.task.action.base import ActionResult
from atuguigu.task.action.runner import ActionRunner, ActionCall
from atuguigu.task.flow.links import StaticLink, ConditionalLink, FallbackLink

from atuguigu.task.flow.models import FlowsList
from atuguigu.task.command.models import Command
from typing import List
from atuguigu.task.flow.models import Flow
from atuguigu.task.flow.steps import FlowStep, StartFlowStep, CollectSlotStep, EndFlowStep, ActionFlowStep


#推进流程进度
class FlowExecutor:
    async def run_task(self, state:DialogueState, commands:List[Command], flow:FlowsList,action_runner:ActionRunner)->List[BotMessage]:
        #定义变量 封装最终数据
        final_message=[]
        #外层循环  专门用来处理步骤中action调用的过程
        while True:
            #在步骤执行过程中 如果遇到action类型 就封装成actioncall对象 返回外循环 执行action
            action_call:ActionCall=self.advance_untill_action(state,flow)
            #特殊action
            if action_call.action_name=='action_listen':
                break
            else:
                action_result:ActionResult=await action_runner.run(state=state,action_call=action_call)
                if action_result.slots_updates and state.active_task is not None:
                    state.set_slots(action_result.slots_updates)
                final_message.extend(action_result.messages)

        return final_message
    #推进步骤实现
    def advance_untill_action(self, state:DialogueState, flow_list:FlowsList)->ActionCall:
        #内层循环
        while True:
            #1 获取当前运行的任务
            current_active_task=state.current_active_task()
            #2 判断current_actibve_task为空
            if current_active_task is None:
                return ActionCall(action_name="action_listen")
            # current_actiove_task不为空
            #获取流程步骤中的id
            current_active_flow_id=current_active_task.flow_id
            flow:Flow = flow_list.get_flow_by_id(current_active_flow_id)
            if flow is None:
                raise ValueError(f"找不到当前任务对应的流程：{current_active_flow_id}")
            step = flow.get_step_by_id(current_active_task.step_id)
            #开始推进
            action_call:ActionCall=self._run_step(state,step,flow_list)
            if action_call is not None:
                return action_call

    def _run_step(self, state:DialogueState, step:FlowStep, flow_list:FlowsList)->ActionCall:
        #step的步骤是不同的 每个类型做的事情也不同
        if isinstance(step,StartFlowStep):
            return self._run_start_step(state,step)
        if isinstance(step,CollectSlotStep):
            return self._run_collect_step(state,step,flow_list)
        if isinstance(step,EndFlowStep):
            return self._run_end_step(state)
        if isinstance(step,ActionFlowStep):
            return self._run_action_step(state,step)
    #1 开始
    def _run_start_step(self, state:DialogueState, step:StartFlowStep)->ActionCall:
        self._advance_next_step(state,step)
        return None

    def _advance_next_step(self, state:DialogueState, step:FlowStep):
        #  获取当前步骤里next的值 设置成当前执行步骤的id
        #获取当前步骤next值
        next_step_id=self._select_next_step(state,step)
        #设置成当前执行步骤的id
        state.current_active_task().step_id=next_step_id

    def _select_next_step(self, state:DialogueState, step:FlowStep)->str:
        for link in step.next:
            # 如果next是字符串 就是无条件的跳转
            if isinstance(link,StaticLink):
                return link.target
            if isinstance(link,ConditionalLink):
                #条件判断 如果成立
                if self._select_condition(state,link.condition):
                    return link.target
            if isinstance(link,FallbackLink):
                return link.target
        return "next not exit"

    def _select_condition(self, state:DialogueState, condition:str)->bool:
        data={
            "slots":state.active_task.slots,
            "context":asdict(state.current_active_task())
        }
        return bool(eval(condition,{},data))


    #2 step类型是end
    def _run_end_step(self, state:DialogueState)->None:
        if state.active_system_task:
            state.end_system_task()
        else:
            state.end_task()
    #3 step类型为action
    def _run_action_step(self, state:DialogueState, step:ActionFlowStep)->ActionCall:
        #步骤推进
        self._advance_next_step(state,step)
        #内层步骤类型为action时 封装actioncall对象 包含action名称和对应的参数 最后返回actioncall

        #在外层循环得到返回的actioncall 根据名称得到action对象 调用
        return self._build_action_call(state,step)

    def _build_action_call(self, state:DialogueState, step:ActionFlowStep)->ActionCall:
        action_name = step.action
        action_args = step.args
        if isinstance(action_args, str):
            action_args = asdict(state.current_active_task())[action_args.split('.')[1]]
        return ActionCall(action_name=action_name, action_kwargs=action_args)

    #4 step类型为collect
    def _run_collect_step(self, state:DialogueState, step:CollectSlotStep, flow_list:FlowsList):
        if state.active_task is None:
            raise ValueError("当前没有活跃的业务任务，无法执行 collect 步骤")
        #1 如果消息是对象类型 要从对象类型中获取槽位数据 设置到state中
        self._fill_to_slots_data(state,step)
        #2 如果槽位数据存在
        if state.active_task.slots.get(step.slot_name):
            #2.1.1 进一步判断是否有validation属性
            if step.validation:
                #有validation 判断条件是否成立 如果成立
                if self._select_condition(state=state,condition=step.validation.condition):
                    #推进next步骤
                    self._advance_next_step(state,step)
                    return None
                #不成立
                else:
            # 执行failure_response 直接给用户返回信息
                    if step.validation.failure_response:
                        return ActionCall(action_name="action_response",action_kwargs=asdict(step.validation.failure_response))
                    else:
                        return ActionCall(action_name="action_response",action_kwargs={
                            "mode":"rephrase",
                            "text":"订单号不能为空"
                        })
            #2..1.2 没有validation
            else:
                #直接推进
                self._advance_next_step(state,step)
                return None


        #3 没有槽位数据
        else:
            # 开启系统流程
            state.start_system_task(CollectSystemContext(
                flow_id="system_collect_information",
                step_id=flow_list.get_flow_by_id("system_collect_information").start_step().id,
                slot_name=step.slot_name,
                response=asdict(step.response),
            ))


    def _fill_to_slots_data(self, state:DialogueState, step:CollectSlotStep):
        if state.focused_object is None or state.active_task.slots.get(step.slot_name):
            return None
        #只有两种类型 一个order订单类型 一个product商品类型
        if step.slot_name=="order_number" and state.focused_object.type=="order":
            #从对象里获取id值 设置到槽里
            #{"order_name":a1002
            state.set_slots({step.slot_name:state.focused_object.id})

        if step.slot_name=="product_id" and state.focused_object.type=="product":
            #{"product_id":12031
            state.set_slots({step.slot_name:state.focused_object.id})




