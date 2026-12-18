from contextlib import asynccontextmanager

from fastapi import FastAPI

from atuguigu.api.dependencies import init_dialogue_engine
from atuguigu.api.routers import chat_router
from atuguigu.infrastructure.database import init_db_engine, close_db_engine
from atuguigu.infrastructure.http_client import init_http_client, close_http_client


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_engine()
    init_http_client()
    await init_dialogue_engine()
    yield  # FASTAPI 处理请求....
    await close_db_engine()  # 应用关闭的时候才执行到
    await  close_http_client()


# 创建fastapi对象，注册路由
app = FastAPI(description="智能客服系统",lifespan=lifespan)

# app = FastAPI(description="智能客服系统")
app.include_router(chat_router)