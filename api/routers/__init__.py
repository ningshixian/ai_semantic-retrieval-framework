"""
路由模块
"""
from .search import router as search_router
from .nlp import router as nlp_router
from .similarity import router as similarity_router
from .update_trigger import router as update_router

__all__ = ["search_router", "nlp_router", "similarity_router", "update_router"]