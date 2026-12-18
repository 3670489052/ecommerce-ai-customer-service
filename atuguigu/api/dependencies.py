"""
web层 获取service对象
service层 获取repository对象 和 engine对象
"""
from sqlalchemy.ext.asyncio import AsyncSession

from atuguigu.engine.builder import build_dialogue_engine
from atuguigu.engine.dialogue_engine import DialogueEngine
from atuguigu.infrastructure import database
from atuguigu.repository.dialogue_state_repository import DialogueStateRepository
from atuguigu.service.dialogue_service import DialogueService
from fastapi import Depends

async def init_dialogue_engine():
    global _dialogue_engine
    _dialogue_engine = build_dialogue_engine()


#创建engine对象
async def get_engine():
    return _dialogue_engine


#获取操作数据库会话对象
async def get_session():
    async with database.async_session() as session:
        yield session

#获取dialogue_state_repository对象
#使用session会话对象 需要注入session对话对象
async def get_dialogue_state_repository(session: AsyncSession=Depends(get_session)):
    return DialogueStateRepository(session)

#获取dialogue_service对象
#注入dialogue_state_repository对象操作mysql数据库  注入engine对象调用llm模型
async def get_dialogue_service(dialogue_state_repository: DialogueStateRepository = Depends(get_dialogue_state_repository)
                                ,dialogue_engine: DialogueEngine = Depends(get_engine)):
    return DialogueService(dialogue_state_repository,dialogue_engine)
