from dataclasses import dataclass

from atuguigu.domain.messages import UserMessage, ProcessResult
from atuguigu.domain.state import DialogueState
from atuguigu.engine.dialogue_engine import DialogueEngine
from atuguigu.repository.dialogue_state_repository import DialogueStateRepository

"""
业务逻辑层 具体调用实现业务
service需要调用repository层的方法 和 engine层的方法 注入到service层
"""
@dataclass
class DialogueService:
    dialogue_state_repository: DialogueStateRepository
    dialogue_engine: DialogueEngine
    #具体业务
    async def process_message(self, user_message: UserMessage)->ProcessResult:
        #1 根据usermessage对象里的senderid 查询历史会话信息
        state:DialogueState = await self.dialogue_state_repository.load_state(user_message.sender_id)

        #####################最核心#############
        #2 根据历史会话信息 + usermessage调用engine方法 进行这一条消息的处理
        result:ProcessResult = await self.dialogue_engine.process_message(state,user_message)
        #3 engine处理这条消息之后 会返回处理之后的完整结果 把这个结果存储在数据库中（只存前一次的记录）
        await self.dialogue_state_repository.save_state(state)
        return result