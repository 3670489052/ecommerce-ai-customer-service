from dataclasses import asdict
from jinja2 import Template
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate

from atuguigu.domain.messages import BotMessage
from atuguigu.domain.state import DialogueState
from atuguigu.prompts.history_builder import HistoryBuilder
from atuguigu.task.action.base import Action, ActionResult
from typing import Any
from atuguigu.infrastructure.llm import llm
#actionresponse 类型的action
class ActionResponse(Action):
    name="action_response"
    async def run(self,state:DialogueState,action_kwargs:dict[str,Any])->ActionResult:
        #从action_kwargs中获取mode
        mode=action_kwargs.get("mode","static")
        #通过action_kwargs获取text
        text=action_kwargs.get("text")
        #文本渲染
        ##订单号{{order_number}}状态是已经发货 将order_number替换成具体值
        text_result=self.xuanran(text,state) if text else ""
        #根据不同的mode进行不同的处理
        #static表示不调用大模型 直接返回渲染之后的文本
        if mode == "static":
            return ActionResult(
                messages=[BotMessage(text=text_result)]
            )

        #先渲染 构建提示词 再让大模型改写 返回改写后的文本
        elif mode == "rephrase":
            #获取提示词
            prompt=action_kwargs.get("prompt")
            #获取渲染文本 构建提示词 调用大模型
            response_text=await self._call_llm(state,prompt,text_result)
            #返回结果
            return ActionResult(
                messages=[BotMessage(text=response_text)]
            )
        #直接用llm改写
        else:
            # 获取提示词
            prompt = action_kwargs.get("prompt")
            #调用llm
            result=await self._call_llm(state,prompt)
            return ActionResult(
                messages=[BotMessage(text=result)]
            )
    #渲染方法
    def xuanran(self, text:str,state:DialogueState)->str:
        #创建模板对象
        template = Template(text)
        current_task = state.current_active_task()
        #渲染模板
        result= template.render(
            slots=state.active_task.slots if state.active_task else {},
            context=asdict(current_task) if current_task else {},
        )
        return result

    #调用llm
    async def _call_llm(self, state:DialogueState, prompt:str, text_result:str='')->str:
        #构建提示词
        prompt_template=PromptTemplate.from_template(
            template=prompt,
            template_format="jinja2",
        )

        #创建调用链
        chain=prompt_template|llm|StrOutputParser()
        #执行ainvoke
        result=await chain.ainvoke({
            "history":HistoryBuilder.build(state.current_session().turns[-5:]),
            "user_message":HistoryBuilder._render_user_message(state.pending_turn.user_message),
            "current_response":text_result,


        })
        return result


