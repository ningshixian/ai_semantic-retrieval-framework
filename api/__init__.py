"""
API模块
"""
from .routers import search_router, nlp_router, similarity_router, update_router

__all__ = ["search_router", "nlp_router", "similarity_router", "update_router"]