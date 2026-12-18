import time
from typing import List

from atuguigu import knowledge
from atuguigu.chitchat.handler import ChitChatHandler
from atuguigu.clarify.response import ClarifyResponder
from atuguigu.domain.messages import UserMessage, ProcessResult, BotMessage, MessageType
from atuguigu.domain.state import DialogueState
from atuguigu.knowledge.handler import KnowLedgeHandler
from atuguigu.plan.turn_plan import TurnPlan, ClarifyReason
from atuguigu.plan.turn_planner import TurnPlanner
from atuguigu.plan.validator import TurnPlanValidator
from atuguigu.task.flow.models import FlowsList
from atuguigu.task.flow.steps import CollectSlotStep
from atuguigu.task.handler import TaskHandler
from atuguigu.task.command.models import Command, SetSlotsCommand


#消息处理引擎
class DialogueEngine:
    def __init__(self,
                 turn_planner: TurnPlanner,
                 turn_plan_validator: TurnPlanValidator,
                 task_handler: TaskHandler,
                 clarify_responder:ClarifyResponder,
                 chitchat_handler:ChitChatHandler,
                 knowledge_handler:KnowLedgeHandler
                 ):
        self.turn_planner = turn_planner
        self.turn_plan_validator = turn_plan_validator
        self.task_handler = task_handler
        self.clarify_responder = clarify_responder
        self.chitchat_handler = chitchat_handler
        self.knowledge_handler = knowledge_handler

    #负责处理一条消息 ：提出一个问题 到回复过程
    async def process_message(self,
                              state: DialogueState,
                              user_message: UserMessage)->ProcessResult:
        #1 准备session
        self._prepare_session(state)

        #2 准备一轮的对话（turn）
        self._begin_turn(state,user_message)
        #3 判断用户消息的类型
        #用户的消息在usermessage中  消息类型在usermessage的type字段中
        #3.1 如果是文本消息
        if user_message.type is MessageType.TEXT:
            msg=await self._hande_text_msg(state,user_message,self.turn_planner,self.task_handler.flow)
        #3.2 如果是对象消息
        else:
            msg=await self._handle_object_msg(state,user_message,self.task_handler.flow)


        #4 提交本轮记录
        state.pending_turn.bot_message.extend(msg)
        state.commit_turn()
        #5 返回消息
        return ProcessResult(
            sender_id=user_message.sender_id,
            message_id=user_message.message_id,
            messages=msg,
        )
    #准备session
    def _prepare_session(self, state: DialogueState):
        #1 获取当前session 判断是否存在
        current_session=state.current_session()
        #2 如果不存在 就创建新的
        if current_session is None:
            #创建新的
            state.start_session()
            return
        #3 如果存在 过期就创建新的 没过期就使用当前这个
        #判断session是否过期 约定60分钟就过期
        now=time.time()#秒的单位
        if now-current_session.last_activity_at>60*60:
            #表示过期了
            #手动过期 系统不会自动过期
            state.close_session()
            state.reset_running_state_for_new_session()
            state.start_session()
        else:
            #更新一下最后一次活跃的时间
            current_session.last_activity_at=now
        return
    #准备turn
    def _begin_turn(self, state: DialogueState, user_message: UserMessage):
        #1 准备当前turn
        state.begin_turn(user_message)
    #处理文本消息
    async def _hande_text_msg(self, state: DialogueState, user_message: UserMessage, turn_planner: TurnPlanner, flows:FlowsList):
        #1 调用tuenplanner方法做意图识别
        #返回turnplan对象
        turn_plan:TurnPlan=await self.turn_planner.predict(state,flows)
        #构建提示词 调用llm 得到执行哪条轨道
        #2 调用turnplanvalidator校验
        #返回bool
        validate=self.turn_plan_validator.validate(state,turn_plan,flows)
        #3 如果校验通过 调用对应的处理器进行执行具体操作
        if not validate.valid:
            #反问澄清
            return await self.clarify_responder.respond(state,validate.reason)

        # 处理器包含 任务流程 知识查询 闲聊 反问澄清
        if turn_plan.task is not None:
            result=await self.task_handler.handle(state,commands=turn_plan.task.commands)
        if turn_plan.knowledge is not None:
            #知識問答
            result = await self.knowledge_handler.handle(state, turn_plan.knowledge.intents)
        if turn_plan.chitchat is not None:
            #閑聊
            result = await self.chitchat_handler.handle(state)
        return result
    #处理对象消息
    async def _handle_object_msg(self, state: DialogueState, user_message: UserMessage,flows:FlowsList)->List[BotMessage]:
        #1 把对象类型的消息构建成command类型
        if user_message.object is not None:
            state.set_focused_object(user_message.object)
        command = self._build_slotcommand_object(user_message, state, flows)
        #2 如果command成功构建了 直接调用taskhandler方法推进
        if command:
            return await self.task_handler.handle(state,commands=command)
        return await self.clarify_responder.respond(
            state,reason=ClarifyReason.OBJECT_REQUIRES_INTENT)

    def _build_slotcommand_object(self, user_message: UserMessage,
                                  state: DialogueState, flows: FlowsList) -> List[Command]:
        user_obj = user_message.object
        task = state.active_task
        if user_obj is None or task is None:
            return []

        # 只填充当前步骤正在收集的槽位。
        flow = flows.get_flow_by_id(task.flow_id)
        step = flow.get_step_by_id(task.step_id) if flow else None
        slot_name = {"order": "order_number", "product": "product_id"}.get(user_obj.type)
        if not isinstance(step, CollectSlotStep) or step.slot_name != slot_name:
            return []
        return [SetSlotsCommand(command="set_slots", slots={slot_name: user_obj.id})]

