from pathlib import Path

from atuguigu.chitchat.handler import ChitChatHandler
from atuguigu.clarify.response import ClarifyResponder
from atuguigu.engine.dialogue_engine import DialogueEngine
from atuguigu.knowledge.handler import KnowLedgeHandler
from atuguigu.knowledge.intents import KNOWLEDGE_INTENTS
from atuguigu.knowledge.provider import FAQProvider, OrderAPIProvider, ProductAPIProvider, RAGProvider
from atuguigu.knowledge.registry import KnowledgeProviderRegistry
from atuguigu.knowledge.responder import KnowledgeResponder
from atuguigu.plan.turn_planner import TurnPlanner
from atuguigu.plan.validator import TurnPlanValidator
from atuguigu.task.action.builder import build_action_runner
from atuguigu.task.action.register import ActionRegister
from atuguigu.task.action.runner import ActionRunner
from atuguigu.task.command.process import CommandProcessor
from atuguigu.task.flow.executor import FlowExecutor
from atuguigu.task.flow.loader import FlowLoader
from atuguigu.task.handler import TaskHandler

# 获取yaml文件路径
PROJECT_DIR = Path(__file__).resolve().parents[2]
FLOW_FILE_DIR = PROJECT_DIR / 'flow_config'
FLOW_YAML_FILE = ["user_flows.yml","system_flows.yml"]

def build_dialogue_engine():
    flow_list = FlowLoader().load_many([FLOW_FILE_DIR / file_name
        for file_name in FLOW_YAML_FILE
    ])

    return DialogueEngine(
        turn_planner=TurnPlanner(),
        turn_plan_validator=TurnPlanValidator(),
        clarify_responder=ClarifyResponder(),
        chitchat_handler=ChitChatHandler(),
        knowledge_handler=KnowLedgeHandler(
            knowledge_intents=KNOWLEDGE_INTENTS,
            provider_registry=KnowledgeProviderRegistry([
                ProductAPIProvider(),
                OrderAPIProvider(),
                FAQProvider(),
                RAGProvider(),
            ]),
            knowledge_responder=KnowledgeResponder(),
        ),
        task_handler=TaskHandler(
            flow=flow_list,
            processor=CommandProcessor(),
            flow_executor=FlowExecutor(),
            action_runner=build_action_runner(),
        ),
    )
