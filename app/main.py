import uvicorn

from app.api.dependencies import get_engine
from app.config.config import settings
from app.infrastructure.http_client import init_http_client
from app.task.action.builder import build_action_runner

if __name__ == "__main__":
    # get_engine()
    # build_action_runner()
    # init_http_client()
    uvicorn.run(
        app="app.api.app:app",
        host=settings.app_host,
        port=settings.app_port,

    )
