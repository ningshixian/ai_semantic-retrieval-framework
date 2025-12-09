"""
搜索路由
"""
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException

from core.services import RetrievalService, RetrievalConfig
from core.interfaces import Document, SearchType
from api.schemas import (
    SearchRequest,
    BatchSearchRequest,
    DocumentRequest,
    UpdateDocumentRequest,
    SearchResponse,
    BatchSearchResponse,
    DocumentResponse,
    StatsResponse,
    SearchResult
)
from api.dependencies import get_retrieval_service

router = APIRouter(prefix="/search", tags=["search"])
logger = logging.getLogger(__name__)


@router.post("", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    service: RetrievalService = Depends(get_retrieval_service)
):
    """搜索文档"""
    try:
        config = RetrievalConfig(
            top_k=request.top_k,
            search_type=SearchType.HYBRID,
            use_rerank=True,
            filters=request.filters,
            score_threshold=request.score_threshold
        )

        documents = service.search(request.query, config)

        results = [
            SearchResult(
                id=doc.id,
                content=doc.content,
                score=doc.score,
                metadata=doc.metadata
            )
            for doc in documents
        ]

        return SearchResponse(
            success=True,
            message="Search completed successfully",
            code=200,
            data=results,
            query=request.query,
            total=len(results)
        )

    except Exception as e:
        logger.error(f"Search failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch", response_model=BatchSearchResponse)
async def batch_search(
    request: BatchSearchRequest,
    service: RetrievalService = Depends(get_retrieval_service)
):
    """批量搜索"""
    try:
        config = RetrievalConfig(
            top_k=request.top_k,
            search_type=SearchType.HYBRID,
            use_rerank=True,
            filters=request.filters
        )

        documents_list = service.batch_search(request.queries, config)

        results = []
        for documents in documents_list:
            batch_results = [
                SearchResult(
                    id=doc.id,
                    content=doc.content,
                    score=doc.score,
                    metadata=doc.metadata
                )
                for doc in documents
            ]
            results.append(batch_results)

        return BatchSearchResponse(
            success=True,
            message="Batch search completed successfully",
            code=200,
            data=results,
            queries=request.queries
        )

    except Exception as e:
        logger.error(f"Batch search failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents", response_model=DocumentResponse)
async def add_document(
    request: DocumentRequest,
    service: RetrievalService = Depends(get_retrieval_service)
):
    """添加文档"""
    try:
        document = Document(
            id="",  # 自动生成ID
            content=request.content,
            metadata=request.metadata or {}
        )

        service.add_documents([document])

        # 获取添加的文档（假设是最后一个）
        stats = service.get_stats()
        total = stats.get("total_documents", 0)

        return DocumentResponse(
            success=True,
            message="Document added successfully",
            code=201,
            data=SearchResult(
                id=str(total),  # 简化处理
                content=request.content,
                score=0.0,
                metadata=request.metadata or {}
            )
        )

    except Exception as e:
        logger.error(f"Add document failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/documents/{doc_id}", response_model=DocumentResponse)
async def update_document(
    doc_id: str,
    request: UpdateDocumentRequest,
    service: RetrievalService = Depends(get_retrieval_service)
):
    """更新文档"""
    try:
        document = Document(
            id=doc_id,
            content=request.content,
            metadata=request.metadata or {}
        )

        success = service.update_document(doc_id, document)

        if not success:
            raise HTTPException(status_code=404, detail="Document not found")

        return DocumentResponse(
            success=True,
            message="Document updated successfully",
            code=200,
            data=SearchResult(
                id=doc_id,
                content=request.content,
                score=0.0,
                metadata=request.metadata or {}
            )
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update document failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/documents/{doc_id}", response_model=DocumentResponse)
async def delete_document(
    doc_id: str,
    service: RetrievalService = Depends(get_retrieval_service)
):
    """删除文档"""
    try:
        success = service.delete_document(doc_id)

        if not success:
            raise HTTPException(status_code=404, detail="Document not found")

        return DocumentResponse(
            success=True,
            message="Document deleted successfully",
            code=200,
            data=None
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete document failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents/{doc_id}", response_model=DocumentResponse)
async def get_document(
    doc_id: str,
    service: RetrievalService = Depends(get_retrieval_service)
):
    """获取文档"""
    try:
        document = service.get_document(doc_id)

        if not document:
            raise HTTPException(status_code=404, detail="Document not found")

        return DocumentResponse(
            success=True,
            message="Document retrieved successfully",
            code=200,
            data=SearchResult(
                id=document.id,
                content=document.content,
                score=document.score,
                metadata=document.metadata
            )
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get document failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/clear", response_model=DocumentResponse)
async def clear_index(
    service: RetrievalService = Depends(get_retrieval_service)
):
    """清空索引"""
    try:
        service.clear()

        return DocumentResponse(
            success=True,
            message="Index cleared successfully",
            code=200,
            data=None
        )

    except Exception as e:
        logger.error(f"Clear index failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=StatsResponse)
async def get_stats(
    service: RetrievalService = Depends(get_retrieval_service)
):
    """获取统计信息"""
    try:
        stats = service.get_stats()

        return StatsResponse(
            success=True,
            message="Stats retrieved successfully",
            code=200,
            data=stats
        )

    except Exception as e:
        logger.error(f"Get stats failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))