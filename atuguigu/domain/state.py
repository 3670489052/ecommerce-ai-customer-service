
from dataclasses import dataclass, field, asdict
from typing import Any
import uuid
import time

from atuguigu.domain.messages import UserMessage, BotMessage, ObjectTypeMessage
from atuguigu.domain.contexts import TaskContext, SystemContext
from typing import Dict
#本轮的对话对象
#用户的一个提问 客服的一个或者多个回答
@dataclass
class Turn:
    #本轮的对话id
    turn_id: str
    #用户的提问
    user_message:UserMessage
    #客服的一个或者多个回答
    bot_message:list[BotMessage]
    def to_dict(self) -> dict[str, Any]:
        return {
            "turn_id": self.turn_id,
            "user_message": self.user_message.to_dict(),
            "bot_message": [msg.to_dict() for msg in self.bot_message],
        }
    @classmethod
    def from_dict(cls,data:dict[str,Any]) -> "Turn":
        return cls(
            turn_id=data["turn_id"],
            user_message=UserMessage.from_dict(data["user_message"]),
            bot_message=[BotMessage.from_dict(msg) for msg in data["bot_message"]]
        )

#会话对象
@dataclass
class Session:
    #会话id
    session_id: str
    #会话开始的时间
    started_at:float
    #最后一次活跃的时间
    last_activity_at:float
    #结束时间
    closed_at:float | None = None
    #多轮对话
    turns:list[Turn] = field(default_factory=list)
    #序列化
    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "started_at": self.started_at,
            "last_activity_at": self.last_activity_at,
            "closed_at": self.closed_at,
            "turns": [turn.to_dict() for turn in self.turns],
        }
    @classmethod
    def from_dict(cls,data:dict[str,Any]) -> "Session":
        return cls(
            session_id=data["session_id"],
            started_at=data["started_at"],
            last_activity_at=data["last_activity_at"],
            closed_at=data.get("closed_at"),
            turns=[Turn.from_dict(turn) for turn in data["turns"]]
        )

#封装用户做操作的全量数据
@dataclass
class DialogueState:
    sender_id: str#用户id
    active_task: TaskContext | None = None #当前活跃任务
    paused_tasks: list[TaskContext] = field(default_factory=list) #当前暂停的任务
    # 当前活跃系统任务
    active_system_task: SystemContext | None = None
    # 当前聚焦的对象
    focused_object:ObjectTypeMessage | None = None
    # 会话列表
    #用户做一个操作可能经过多轮对话
    sessions: list[Session] = field(default_factory=list)
    # 当前会话id
    current_session_id: str | None = None
    #当前正在处理的轮次
    pending_turn: Turn | None = None
    def to_dict(self) -> dict[str, Any]:
        return {
            "sender_id": self.sender_id,
            "active_task": self.active_task.to_dict() if self.active_task else None,
            "paused_tasks": [task.to_dict() for task in self.paused_tasks],
            "active_system_task": self.active_system_task.to_dict() if self.active_system_task else None,
            "focused_object": self.focused_object.to_dict() if self.focused_object else None,
            "sessions": [session.to_dict() for session in self.sessions],
            "current_session_id": self.current_session_id,
            "pending_turn": self.pending_turn.to_dict() if self.pending_turn else None,
        }
    @classmethod
    def from_dict(cls,data:dict[str,Any]) -> "DialogueState":
        return cls(
            sender_id=data["sender_id"],
            active_task=TaskContext.from_dict(data["active_task"]) if data.get("active_task") is not None else None,
            paused_tasks=[TaskContext.from_dict(task) for task in data["paused_tasks"]],
            active_system_task=SystemContext.from_dict(data["active_system_task"]) if data.get("active_system_task") is not None else None,
            focused_object=ObjectTypeMessage.from_dict(data["focused_object"]) if data.get("focused_object") is not None else None,
            sessions=[Session.from_dict(session) for session in data["sessions"]],
            current_session_id=data["current_session_id"],
            pending_turn=Turn.from_dict(data["pending_turn"]) if data.get("pending_turn") is not None else None,
                   )

    #任务相关的状态
    #开始任务
    def start_task(self,task:TaskContext):
        self.active_task=task

    #结束任务
    def end_task(self):
        self.active_task=None

    #取消任务
    def cancel_task(self):
        self.active_task=None
        self.active_system_task=None

    #中断任务
    def interrupt_task(self,):
        self.paused_tasks.append(self.active_task)
        self.active_task=None

    #恢复任务
    def resume_task(self,flow_id:str=None)->bool:

        if flow_id is None:
            task=self.paused_tasks[-1]
            self.active_task=task
            return True
        #从paused_tasks中获取中断的任务 找到和flow_id相同的中断的任务
        for task in self.paused_tasks:
            if task.flow_id==flow_id:
                self.active_task=task
                self.paused_tasks.remove(task)
                return True
        return False


    #系统任务开始和结束
    def start_system_task(self, system_context: SystemContext):
        self.active_system_task = system_context


    def end_system_task(self):
        self.active_system_task = None


    #槽位相关方法
    def set_slots(self,slots:Dict[str,Any]):
        self.active_task.slots.update(slots)
    def remove_slots(self,slot_name:str):
        self.active_task.slots.pop(slot_name)




    #当前信息(当前任务、当前session)
    # 当前正在执行的任务(系统流程、业务任务)
    def current_active_task(self):
    # 先获取系统流程 如果获取不到 获取业务任务
        return self.active_system_task or self.active_task

    # 当前当前的session
    def current_session(self)->Session | None:
        for session in self.sessions:
            if session.session_id == self.current_session_id:
                return session
        return None

    def start_session(self): # 开启session
        if self.current_session() is None:
            now = time.time()
            session=Session(session_id=str(uuid.uuid4()),
            started_at=now, last_activity_at=now)
            self.sessions.append(session)
            self.current_session_id=session.session_id

    def close_session(self):
        if self.current_session() is not None:
            # 1. 修改session的时间closed_at
            self.current_session().closed_at = time.time()
            # 2. 清空当前的session_id
            self.current_session_id = None

    def reset_running_state_for_new_session(self):
        """
        session会话超时(60min超时时间)
        :return: |
        """
        self.active_task = None
        self.active_system_task = None
        self.paused_tasks = []
        self.focused_object = None
        self.pending_turn = None
        self.current_session_id = None

    def begin_turn(self, message: UserMessage):
        if self.current_session():
            turn = Turn(turn_id=str(uuid.uuid4()),
                    user_message=message, bot_message=[])
            self.pending_turn = turn

    def commit_turn(self):
        if self.current_session():
            self.current_session().turns.append(self.pending_turn)
            self.pending_turn = None

    #

    def set_focused_object(self, focused_object: ObjectTypeMessage):
        self.focused_object = focused_object

