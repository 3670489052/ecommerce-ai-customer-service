"""
消息分为
用户消息
机器人消息

消息类型分为
文本
对象


序列化 对象-》字典
反序列化 字典-》对象
"""
from dataclasses import dataclass,field
from enum import Enum
from typing import Dict,Any

#消息类型 文本text 对象object
#enum枚举类型
class MessageType(Enum):
    TEXT = "text"
    OBJECT = "object"
#对象类型消息
@dataclass
class ObjectTypeMessage:
    id:str
    type:str
    title:str=""
    # attributes:dict
    #每次都创建一个新的字典对象 不会使用之前的字典
    attributes:Dict[str,Any]=field(default_factory=dict)
    #序列化对象 -》字典
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id":self.id,
            "type":self.type,
            "title":self.title,
            "attributes":self.attributes
        }

    #反序列化字典 -》对象
    #cls 当前类
    @classmethod
    def from_dict(cls,dict_data:Dict[str,Any]) -> "ObjectTypeMessage":
        return cls(
            id=dict_data["id"],
            type=dict_data["type"],
            title=dict_data["title"],
            attributes=dict_data["attributes"]
        )
@dataclass
class UserMessage:
    #用户id
    sender_id:str
    message_id: str
    type:MessageType#消息类型 文本或对象
    text: str | None = None#文本消息
    object: ObjectTypeMessage | None = None#对象消息
    #序列化
    def to_dict(self) -> Dict[str, Any]:
        return {
            "sender_id":self.sender_id,
            "message_id":self.message_id,
            "type":self.type.value,
            "object":self.object.to_dict() if self.object else None, #调用object的to_dict方法
            "text":self.text
        }

    #反序列化
    @classmethod
    def from_dict(clz,data:Dict[str,Any]) -> "UserMessage":
        return clz(
            sender_id=data["sender_id"],
            message_id=data["message_id"],
            type=MessageType(data["type"]),
            text=data["text"],
            object=ObjectTypeMessage.from_dict(data["object"]) if data["object"] else None
        )


@dataclass
class BotMessage:
        text: str | None = None
        object: ObjectTypeMessage | None = None

        def to_dict(self) -> dict[str, Any]:
            return {
                "text": self.text,
                "object": self.object.to_dict() if self.object else None,
            }

        @classmethod
        def from_dict(clz, data: dict[str, Any]) -> "BotMessage":
            return clz(
                text=data["text"],
                object=ObjectTypeMessage.from_dict(data["object"]) if data["object"] else None,)

@dataclass
class ProcessResult:
    sender_id: str
    message_id: str
    messages: list[BotMessage]
