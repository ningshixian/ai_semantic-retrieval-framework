"""
主应用入口
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from api.routers import search_router, nlp_router, similarity_router, update_router

# 配置日志
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    logger.info("=== Application Startup ===")
    logger.info(f"Environment: {settings.env}")
    logger.info(f"Debug mode: {settings.debug}")
    logger.info(f"Host: {settings.host}")
    logger.info(f"Port: {settings.port}")

    yield

    # 关闭时
    logger.info("=== Application Shutdown ===")


def create_app() -> FastAPI:
    """创建FastAPI应用"""
    app = FastAPI(
        title="Semantic Retrieval Framework",
        description="通用语义检索框架，支持多种检索算法和自然语言处理功能",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None
    )

    # CORS中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.debug else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    app.include_router(search_router)
    app.include_router(nlp_router)
    app.include_router(similarity_router)
    app.include_router(update_router)

    # 健康检查端点
    @app.get("/health")
    async def health_check():
        """健康检查"""
        return {
            "status": "healthy",
            "service": "semantic-retrieval-framework",
            "version": "1.0.0"
        }

    @app.get("/")
    async def root():
        """根端点"""
        return {
            "message": "Welcome to Semantic Retrieval Framework",
            "docs": "/docs" if settings.debug else "Disabled in production",
            "version": "1.0.0"
        }

    return app


# 创建应用实例
app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        workers=settings.workers,
        log_level="debug" if settings.debug else "info"
    )