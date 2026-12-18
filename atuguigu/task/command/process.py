from atuguigu.domain.contexts import CanceledSystemContext, StartSystemContext, ResumedSystemContext, \
    InterruptedSystemContext
from atuguigu.domain.state import DialogueState
from atuguigu.task.command.models import Command, StartFlowCommand, SetSlotsCommand, CancelFlowCommand, ResumeFlowCommand
from atuguigu.task.flow.models import FlowsList
from atuguigu.domain.contexts import TaskContext


class CommandProcessor:
    def run(
            self,
            commands: list[Command],
            state: DialogueState,
            flows: FlowsList,
    ) -> None:
        for command in commands:
            self._apply(command, state, flows)

    def _apply(self, command:Command, state:DialogueState, flows_list:FlowsList):
        #1 对command进行类型判断
        if isinstance(command, StartFlowCommand):
            self._handle_start_flow(command, state, flows_list)
        elif isinstance(command, SetSlotsCommand):
            self._handle_set_slots(command, state)
        elif isinstance(command, CancelFlowCommand):
            self._handle_cancel_flow(state, flows_list)
        elif isinstance(command, ResumeFlowCommand):
            self._handle_resume_flow(command, state, flows_list)


    #更新槽数据 更新state状态
    def _handle_set_slots(self, command:SetSlotsCommand, state:DialogueState):
        if state.active_task is not None:
            state.set_slots(command.slots)
    #取消当前业务流程
    def _handle_cancel_flow(self, state, flows_list):
        #获取当前活跃的任务
        task=state.active_task
        #激活系统取消流程
        #创建系统取消流程对象canceledsystemcontext
        #flow_id flow_name
        #获取取消流程id和名称
        canceled_flow_id=task.flow_id
        flow=flows_list.get_flow_by_id((canceled_flow_id))
        canceled_flow_name=flow.name
        #创建系统取消流程对象 canceledsystemcontext
        self._active_cancel_system(state,flows_list,canceled_flow_name,canceled_flow_id)

############################################################################################################################
    #激活系统取消流程
    def _active_cancel_system(self, state:DialogueState, flows_list, canceled_flow_name, canceled_flow_id):
        flow=flows_list.get_flow_by_id(("system_task_canceled"))
        state.start_system_task(
            CanceledSystemContext(
                flow_id=flow.id,
                step_id=flow.start_step().id,
                canceled_flow_id=canceled_flow_id,
                canceled_flow_name=canceled_flow_name,
            )
        )
    # 激活系统中断流程
    @staticmethod
    def _activate_interrupted_system_task(
        state: DialogueState,
        flows_list: FlowsList,
        *,
        interrupted_flow_id: str,
        interrupted_flow_name: str,
        started_flow_id: str,
        started_flow_name: str,
    ):
        flow = flows_list.get_flow_by_id("system_task_interrupted")
        state.start_system_task(
            InterruptedSystemContext(
                flow_id=flow.id,
                step_id=flow.start_step().id,
                interrupted_flow_id=interrupted_flow_id,
                interrupted_flow_name=interrupted_flow_name,
                started_flow_id=started_flow_id,
                started_flow_name=started_flow_name,
            )
        )

    # 激活系统恢复流程
    @staticmethod
    def _activate_resumed_system_task(
        state: DialogueState,
        flows_list: FlowsList,
        *,
        resumed_flow_id: str,
        resumed_flow_name: str,
    ):
        flow = flows_list.get_flow_by_id("system_task_resumed")
        state.start_system_task(
            ResumedSystemContext(
                flow_id=flow.id,
                step_id=flow.start_step().id,
                resumed_flow_id=resumed_flow_id,
                resumed_flow_name=resumed_flow_name,
            )
        )

    # 激活系统开始流程
    @staticmethod
    def _activate_started_system_task(
        state: DialogueState,
        flows_list: FlowsList,
        *,
        started_flow_id: str,
        started_flow_name: str,
    ):
        flow = flows_list.get_flow_by_id("system_task_started")
        state.start_system_task(
            StartSystemContext(
                flow_id=flow.id,
                step_id=flow.start_step().id,
                started_flow_id=started_flow_id,
                started_flow_name=started_flow_name,
            )
        )


    ##################################################################################
    #开启新的业务流程
    def _handle_start_flow(self, command:StartFlowCommand, state: DialogueState, flows_list: FlowsList):
        #1前置校验
        #1.1 结束之前系统任务
        state.end_system_task()
        #1.2 判断command的流程id是否存在
        if command.flow.startswith("system_"):
            raise ValueError("不能开启系统流程任务")
        #1.3 判断command中的流程id是否存在
        target_flow=flows_list.get_flow_by_id(command.flow)
        if target_flow is None:
            raise ValueError("开启流程id不存在")
        #2 获取当前正在处理的任务 做判断
        active_task=state.active_task

        #2.1 如果当前存在正在处理的任务
        if active_task is not None:
            #  子分支1 活跃任务==本次启动的流程（flow_id相同）
            if active_task.flow_id==command.flow:
                #不需要重复启动 继续运行
                return
            # 子分支2 活跃任务！=本次启动的流程
            # 获取active_task的flow_id 和名称
            interrupted_flow_id = active_task.flow_id
            flow = flows_list.get_flow_by_id(interrupted_flow_id)
            interrupted_flow_name = flow.name
            #1 先中断当前活跃任务
            state.interrupt_task()
            #2 判断当前新开启的任务是否在之前就中断过
            #中断任务列表中不存在我现在要开启的任务
            if not state.resume_task(command.flow):
                # 获取中断id
                start_flow_id = command.flow
                # 获取中断流程名称
                flow = flows_list.get_flow_by_id(start_flow_id)
                start_flow_name = flow.name
                #开启新的任务
                state.start_task(TaskContext(
                    flow_id=command.flow,
                    step_id=target_flow.start_step().id,
                ))
            else:
        # 中断任务列表中存在我现在要开启的任务
                #把存在中断列表中的任务恢复出来
                #获取中断id
                start_flow_id=command.flow
                #获取中断流程名称
                flow=flows_list.get_flow_by_id(start_flow_id)
                start_flow_name=flow.name
            # 统一调用_activate_interrupted_system_task
            self._activate_interrupted_system_task(
                state,
                flows_list,
                interrupted_flow_id=interrupted_flow_id,
                interrupted_flow_name=interrupted_flow_name,
                started_flow_id=start_flow_id,
                started_flow_name=start_flow_name,
            )
            return



        #2.2 如果当前不存在正在处理的任务
        else:
            #判断新开启的任务在暂停列表中存在
            resumed=state.resume_task(command.flow)
            #如果暂停列表中存在
            if resumed:
                #恢复
                flow=flows_list.get_flow_by_id(resumed.flow_id)
                self._activate_resumed_system_task(state,flows_list,resumed_flow_id=resumed.flow_id,resumed_flow_name=flow.name)
                return
            #如果暂停列表中不存在
            #开启新的任务
            state.start_task(TaskContext(
                flow_id=command.flow,
                step_id=target_flow.start_step().id,
            ))
            #激活系统开始流程
            flow=flows_list.get_flow_by_id(command.flow)
            self._activate_started_system_task(state,flows_list,started_flow_id=command.flow,started_flow_name=flow.name)



#恢复任务的流程
    def _handle_resume_flow(self, command:ResumeFlowCommand, state:DialogueState, flows_list: FlowsList):
            #1 校验commandflowid
            if command.flow is not None:
                #判断流程id是否存在与flowlist中
                target_flow=flows_list.get_flow_by_id(command.flow)
                if target_flow is None:
                    raise ValueError("流程不存在")
                #记录流程id和名称为了后面使用
                target_flow_id=target_flow.id
                target_flow_name=target_flow.name
            else:#如果command.flow为空 从中断的任务的列表中获取最新任务
                if not state.paused_tasks:
                    return
                #获取最新的任务
                top_task=state.paused_tasks[-1]
                target_flow_id = top_task.flow_id
                target_flow=flows_list.get_flow_by_id(target_flow_id)
                target_flow_name = target_flow.name
            #2获取当前活跃的任务
            active_task=state.active_task
            #2.1 活跃任务存在
            if active_task is not None:
                #判断活跃任务是否是当前要恢复的任务
                if active_task.flow_id==target_flow_id:
                    #不需要重复恢复 继续运行
                    return
                #如果不是当前要恢复的任务 则中断当前活跃任务
                #把当前活跃的任务中断 尝试恢复任务target flow
                state.interrupt_task()
                #记录当前中断的任务id和名称
                interrupted_flow_id = active_task.flow_id
                flow = flows_list.get_flow_by_id(interrupted_flow_id)
                interrupted_flow_name = flow.name
                #尝试恢复任务
                #恢复失败
                if not state.resume_task(target_flow_id):
                    # 回滚
                    state.resume_task()
                    return
                #恢复成功
                else:
                    #激活系统任务
                    self._activate_interrupted_system_task(
                        state,flows_list,interrupted_flow_id=interrupted_flow_id,interrupted_flow_name=interrupted_flow_name,
                        started_flow_id=target_flow_id,started_flow_name=target_flow_name,
                    )

            #2。2 活跃任务不存在
            else:
                # 尝试恢复任务
                # 恢复失败
                if not state.resume_task(target_flow_id):
                    #  回滚
                    state.resume_task()
                    return
                #激活系统任务
                self._activate_resumed_system_task(
                    state,flows_list,resumed_flow_id=target_flow_id,resumed_flow_name=target_flow_name,
                )
