"""
在repository层 实现数据库
操作数据库和会话asyncsession注入进来
load_state 根据senderid 查询历史会话信息
save_state 保存会话信息到数据库 如果senderid不存在 则创建新记录 存在就更新
"""
from dataclasses import dataclass
from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.ext.asyncio import AsyncSession
import json
from atuguigu.domain.state import DialogueState
from atuguigu.repository.dialogue_state import DialogueStateRecord


@dataclass
class DialogueStateRepository:
    # 操作数据库和asyncsession注入进来
    session: AsyncSession
    async def load_state(self, sender_id)->DialogueState:
        #用sqlalchemy方法构建sql语句
        sql=select(DialogueStateRecord).where(DialogueStateRecord.sender_id==sender_id)
        # 调用session执行sql语句
        result=await self.session.execute(sql)
        # 从结果集中获取记录
        #获取一条数据 如果不存在 则返回None
        state=result.scalar_one_or_none()
        #封装为domain DialogueState对象
        if state:
            dialogue_state:DialogueState=DialogueState.from_dict(json.loads(state.state_json))
            return dialogue_state
        else:
            return DialogueState(sender_id=sender_id)


    async def save_state(self, state:DialogueState):
        # 构建sql语句
        # INSERT INTO dialogue_states(sender_id, state_json) VALUES('1','{ .... }')
        state_json_str=json.dumps(state.to_dict())
        insert_sql=insert(DialogueStateRecord).values(sender_id=state.sender_id,state_json=state_json_str)


        # 需求:如果sender_id不存在添加,如果存在更新
        # 实现方式一:
        # 1 根据sender_id查询数据库,得到结果
        # 2 对查询结果判断,如果不存在结果,添加
        # 如果结果存在, 更新(构建更新sql语句)

        # 实现方式二:
        # 使用sqlalchemy封装方式实现
        upsert_stmt=insert_sql.on_duplicate_key_update(state_json=insert_sql.inserted.state_json)
        # 调用session执行sql语句
        await self.session.execute(upsert_stmt)
        # 提交事务
        await self.session.commit()
