"""
全量更新 && 增量更新
"""
import logging
from typing import Dict, List, Optional, Set, Tuple, Union, Any
import json
import traceback
import gc
import torch
import uvicorn
from fastapi import APIRouter, Depends, HTTPException, Request

from api.dependencies import (
    get_retriever,
    get_retrieval_service
)
from plugins.retrievers.mock_retriever import MockRetriever
from core.services import RetrievalService

router = APIRouter(prefix="/update", tags=["update"])
logger = logging.getLogger(__name__)


def torch_gc():
    """释放 PyTorch 的 GPU 缓存"""
    try:
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.ipc_collect()
        print("GPU 内存清理完成！")
    except Exception as e:
        print(f"清理内存时出错: {e}")


@router.post("/retriever/update")
async def update_retriever(
    request: Request,
    retriever: MockRetriever = Depends(get_retriever),
    retrieval_service: RetrievalService = Depends(get_retrieval_service)
):
    """更新检索器"""
    try:
        changes = {}
        stats_before = retriever.get_stats()

        if request.operation == "reload":
            # 重新加载数据
            data_file = f"{retrieval_service.retriever.data_file}"
            retriever._load_sample_data(data_file)
            # retriever._create_sample_data()
            changes["operation"] = "reloaded_data"

        elif request.operation == "reindex":
            # 重新索引（对于MockRetriever，就是重新加载）
            retriever.clear()
            # retriever = get_retriever()
            changes["operation"] = "reindexed"
        
        elif request.operation == "incremental":
            # 增量更新（对于MockRetriever，就是upsert）
            mock_new_docs = retriever._create_sample_data()
            retriever.upsert_documents(mock_new_docs)
            changes["operation"] = "incremental"
            logger.info("知识增量更新 finished!")

        elif request.operation == "clear_cache":
            # 清除缓存（MockRetriever没有缓存，记录操作）
            changes["operation"] = "cache_cleared"
            changes["note"] = "Mock retriever doesn't have cache"

        else:
            raise HTTPException(status_code=400, detail=f"Invalid operation: {request.operation}")

        # 获取更新后的统计
        stats_after = retriever.get_stats()
        changes["stats_before"] = stats_before
        changes["stats_after"] = stats_after
        changes["document_count_change"] = (
            stats_after.get("total_documents", 0) -
            stats_before.get("total_documents", 0)
        )

        torch_gc()
        return {
            "success": True,
            "message": f"Retriever {request.operation} completed successfully",
            "code": 200,
            "operation": request.operation,
            "config": request.config,
            "changes": changes
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Retriever update failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/retriever/status")
async def get_retriever_status(
    retriever: MockRetriever = Depends(get_retriever)
):
    """获取检索器状态"""
    try:
        stats = retriever.get_stats()

        return {
            "success": True,
            "message": "Retriever status retrieved successfully",
            "code": 200,
            "data": stats
        }

    except Exception as e:
        logger.error(f"Get retriever status failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))