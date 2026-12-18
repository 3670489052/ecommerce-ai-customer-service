from pathlib import Path
from typing import Dict, List

import yaml

from atuguigu.task.flow.models import FlowsList, FlowSlot, Flow
from atuguigu.task.flow.steps import FlowStep, CollectSlotStep


class FlowLoader:
    #加载单个文件
    def load(self,path:Path)->FlowsList:
        with open(path,'r',encoding="utf-8") as f:
            #data是yaml转成字典
            data=yaml.safe_load(f)
            print(data)
            # 从data中获取slots（system_flows.yml 没有 slots 节，缺省为空字典）
            slots = self._load_slots(data.get("slots") or {})
            #从data中获取flows
            flows=self._load_flows(data.get("flows") or {},slots)
        #返回数据
        return FlowsList(flows=flows,slots=slots)



    #加载多个文件
    def load_many(self,paths:List[Path])->FlowsList:
        flows:List[Flow]=[]
        slots:Dict[str, FlowSlot]={}
        for path in paths:
            #调用单个文件的方法
            flows_list:FlowsList=self.load(path)
            #放到flows中
            flows.extend(flows_list.flows)
            #放到slots中
            slots.update(flows_list.slots)
        return FlowsList(flows=flows,slots=slots)



    def _load_flows(self, flows_data:dict[str,dict],slots_data:Dict[str, FlowSlot])->List[Flow]:
        #封装数据
        flows:List[Flow]=[]
        #flows_data遍历字典
        for flow_id,flow_data in flows_data.items():
            #从每个flow_data中获取steps 把每个flowdata中的stpe数据封装成对象形式 flowstep
            steps:List[FlowStep]=[
                FlowStep.from_dict(step_data)
                for step_data in flow_data['steps']
            ]
            #获取步骤列表中的每个步骤 找到步骤类型是collect
            flow_slots:List[FlowSlot]=[]
            for step in steps:
                    if isinstance(step,CollectSlotStep):
                        flow_slots.append(slots_data[step.slot_name])
            #封装flow对象
            flow:Flow=Flow(
                id=flow_id,
                description=flow_data.get("description",""),
                steps=steps,
                slots=flow_slots,
                name=flow_data.get("name",""),
            )
            flows.append(flow)
        return flows




    def _load_slots(self, slots_data:dict[str,dict])->Dict[str, FlowSlot]:
        #封装数据
        slots={}
        #遍历字典
        for s_name,s_data in slots_data.items():
            slots[s_name]=FlowSlot(**s_data,name=s_name)
        return slots
if __name__ == '__main__':
    path = Path(__file__).parents[3] / "flow_config" / "user_flows.yml"
    loader=FlowLoader()
    flows_list=loader.load(path)
    print("-"*50)
    print(flows_list)
