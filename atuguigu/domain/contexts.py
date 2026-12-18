from typing import Dict,Any
from dataclasses import dataclass, field, asdict


#业务任务的执行快照（用户想做的事情)
@dataclass
class TaskContext:
    flow_id:str #任务id
    step_id:str #步骤id
    slots:Dict[str,Any]=field(default_factory=dict) #收集槽数据 字典
    #序列化
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    #反序列化
    @classmethod
    def from_dict(cls,data:Dict[str,Any]) -> "TaskContext":
        return cls(
            flow_id=data["flow_id"],
            step_id=data["step_id"],
            slots=data["slots"]
        )

# ** 系统流程 ** 的执行快照(系统插播的过场)
@dataclass
class SystemContext:
    flow_id:str
    step_id:str
    #序列化
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    #反序列化

    @classmethod
    def from_dict(cls,data:Dict[str,Any]) -> "SystemContext":
        cls=FLOW_ID_TO_CONTEXT_CLASS[data["flow_id"]]
        return cls(**data)

#任务正常开始的类
@dataclass
class StartSystemContext(SystemContext):
    started_flow_id:str=""
    started_flow_name:str=""
#中断任务的类
@dataclass
class InterruptedSystemContext(SystemContext):
    #中断的业务流程id和名称
    interrupted_flow_id: str = ""
    interrupted_flow_name: str = ""
    #重新开始的业务流程id和名称
    started_flow_id: str = ""
    started_flow_name: str = ""



@dataclass
class CanceledSystemContext(SystemContext):
    canceled_flow_id: str = ""
    canceled_flow_name: str = ""


@dataclass
class ResumedSystemContext(SystemContext):
    resumed_flow_id: str = ""
    resumed_flow_name: str = ""


@dataclass
class CollectSystemContext(SystemContext):
    slot_name: str = ""
    response: dict[str, Any] = field(default_factory=dict)

FLOW_ID_TO_CONTEXT_CLASS = {
    "system_task_started": StartSystemContext,
    "system_task_interrupted": InterruptedSystemContext,
    "system_task_canceled": CanceledSystemContext,
    "system_task_resumed": ResumedSystemContext,
    "system_collect_information": CollectSystemContext
}


