import importlib
import inspect
import pkgutil

from atuguigu.task.action.base import Action
from atuguigu.task.action.inner.listen import ActionListen
from atuguigu.task.action.inner.response import ActionResponse
from atuguigu.task.action.register import ActionRegister
from atuguigu.task.action.runner import ActionRunner, ActionCall


def register_builtin_actions(action_runner: ActionRunner):
    action_runner.register.registerAction(ActionResponse())
    action_runner.register.registerAction(ActionListen())


def register_custom_actions(action_runner: ActionRunner):
    package = importlib.import_module("atuguigu.task.action.customer")

    for _, module_name, is_pkg in pkgutil.iter_modules(package.__path__, prefix=f"{package.__name__}."):
        if is_pkg:
            continue

        module = importlib.import_module(module_name)

        for _, obj in inspect.getmembers(module, inspect.isclass):
            if not issubclass(obj, Action) or obj is Action:
                continue
            if obj.__module__ != module.__name__:
                continue

            action_runner.register.registerAction(obj())

def build_action_runner() -> ActionRunner:
    action_runner = ActionRunner(ActionRegister())
    register_builtin_actions(action_runner)
    register_custom_actions(action_runner)
    return action_runner
