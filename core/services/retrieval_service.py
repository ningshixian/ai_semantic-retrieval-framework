"""
检索服务
组合多个检索器和排序器，提供统一的检索接口
"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from ..interfaces import (
    BaseRetriever,
    BaseRanker,
    BaseEmbedder,
    Document,
    SearchType
)
from config import settings

logger = logging.getLogger(__name__)


@dataclass
class RetrievalConfig:
    """检索配置"""
    top_k: int = 10
    search_type: SearchType = SearchType.HYBRID
    use_rerank: bool = True
    filters: Optional[Dict[str, Any]] = None
    score_threshold: Optional[float] = None


class RetrievalService:
    """检索服务"""

    def __init__(
        self,
        retriever: BaseRetriever,
        ranker: Optional[BaseRanker] = None,
        embedder: Optional[BaseEmbedder] = None
    ):
        self.retriever = retriever
        self.ranker = ranker
        self.embedder = embedder
        self.logger = logging.getLogger(__name__)

    def search(
        self,
        query: str,
        config: Optional[RetrievalConfig] = None
    ) -> List[Document]:
        """
        执行检索

        Args:
            query: 查询文本
            config: 检索配置

        Returns:
            检索结果文档列表
        """
        if config is None:
            config = RetrievalConfig()

        self.logger.info(f"Searching for query: {query[:50]}...")

        try:
            # 1. 召回阶段
            candidates = self.retriever.search(
                query=query,
                top_k=config.top_k * 2,  # 召回更多结果供排序
                search_type=config.search_type,
                filters=config.filters
            )

            if not candidates:
                self.logger.info("No candidates found")
                return []

            # 2. 排序阶段（如果启用且有序器）
            if config.use_rerank and self.ranker and len(candidates) > 1:
                self.logger.debug(f"Reranking {len(candidates)} candidates")
                candidates = self.ranker.rerank(
                    query=query,
                    documents=candidates,
                    top_k=config.top_k
                )
            else:
                # 只取top_k个结果
                candidates = candidates[:config.top_k]

            # 3. 阈值过滤
            if config.score_threshold is not None:
                candidates = [
                    doc for doc in candidates
                    if doc.score >= config.score_threshold
                ]

            # 4. 记录日志
            self.logger.info(
                f"Search completed. Found {len(candidates)} results. "
                f"Top score: {candidates[0].score if candidates else 0:.4f}"
            )

            return candidates

        except Exception as e:
            self.logger.error(f"Search failed: {e}", exc_info=True)
            raise

    def add_documents(self, documents: List[Document]) -> None:
        """添加文档"""
        self.logger.info(f"Adding {len(documents)} documents")
        self.retriever.add_documents(documents)

    def delete_document(self, doc_id: str) -> bool:
        """删除文档"""
        self.logger.info(f"Deleting document: {doc_id}")
        return self.retriever.delete_document(doc_id)

    def update_document(self, doc_id: str, document: Document) -> bool:
        """更新文档"""
        self.logger.info(f"Updating document: {doc_id}")
        return self.retriever.update_document(doc_id, document)

    def get_document(self, doc_id: str) -> Optional[Document]:
        """获取文档"""
        return self.retriever.get_document(doc_id)

    def clear(self) -> None:
        """清空索引"""
        self.logger.info("Clearing index")
        self.retriever.clear()

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        stats = self.retriever.get_stats()
        stats.update({
            "has_ranker": self.ranker is not None,
            "has_embedder": self.embedder is not None
        })
        return stats

    def batch_search(
        self,
        queries: List[str],
        config: Optional[RetrievalConfig] = None
    ) -> List[List[Document]]:
        """批量检索"""
        if config is None:
            config = RetrievalConfig()

        self.logger.info(f"Batch searching {len(queries)} queries")

        results = []
        for query in queries:
            try:
                docs = self.search(query, config)
                results.append(docs)
            except Exception as e:
                self.logger.error(f"Failed to search query '{query}': {e}")
                results.append([])

        return results