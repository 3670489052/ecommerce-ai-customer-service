import uvicorn

from atuguigu.api.dependencies import get_engine
from atuguigu.config.config import settings
from atuguigu.infrastructure.http_client import init_http_client
from atuguigu.task.action.builder import build_action_runner

if __name__ == "__main__":
    # get_engine()
    # build_action_runner()
    # init_http_client()
    uvicorn.run(
        app="atuguigu.api.app:app",
        host=settings.app_host,
        port=settings.app_port,

    )
