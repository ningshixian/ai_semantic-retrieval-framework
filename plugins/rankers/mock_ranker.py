"""
Mock排序器
用于演示和测试
"""
import random
from typing import List, Optional

from core.interfaces import BaseRanker, Document


class MockRanker(BaseRanker):
    """Mock排序器"""

    def __init__(self, seed: int = 42):
        self.seed = seed
        random.seed(seed)

    def rerank(
        self,
        query: str,
        documents: List[Document],
        top_k: Optional[int] = None
    ) -> List[Document]:
        """模拟重排序"""
        if not documents:
            return []

        # 复制文档以避免修改原始数据
        ranked_docs = []
        for doc in documents:
            ranked_doc = Document(
                id=doc.id,
                content=doc.content,
                metadata=doc.metadata.copy(),
                score=doc.score
            )
            ranked_docs.append(ranked_doc)

        # 简单排序逻辑
        query_lower = query.lower()

        for doc in ranked_docs:
            # 基于原始分数
            base_score = doc.score

            # 查询长度因素
            query_len_factor = min(len(query_lower) / 100, 1.0)

            # 文档长度因素（中等长度文档优先）
            doc_len = len(doc.content)
            if doc_len < 10:
                length_factor = 0.7
            elif doc_len > 200:
                length_factor = 0.8
            else:
                length_factor = 1.0

            # 元数据因素
            metadata_factor = 1.0
            if "category" in doc.metadata:
                # 某些类别优先
                preferred_categories = ["account", "login", "support"]
                if doc.metadata["category"] in preferred_categories:
                    metadata_factor = 1.1

            # 计算最终分数
            final_score = base_score * query_len_factor * length_factor * metadata_factor

            # 添加一些随机性
            final_score += random.uniform(-0.02, 0.02)
            final_score = max(0.0, min(1.0, final_score))

            doc.score = final_score

        # 按分数排序
        ranked_docs.sort(key=lambda x: x.score, reverse=True)

        if top_k is not None:
            ranked_docs = ranked_docs[:top_k]

        return ranked_docs

    def compute_score(self, query: str, document: Document) -> float:
        """计算分数"""
        # 简单实现：基于关键词匹配
        query_words = set(query.lower().split())
        doc_words = set(document.content.lower().split())

        if not query_words:
            return 0.0

        overlap = len(query_words & doc_words)
        score = overlap / len(query_words)

        # 添加随机性
        score += random.uniform(-0.05, 0.05)
        return max(0.0, min(1.0, score))

    def batch_rerank(
        self,
        queries: List[str],
        documents_list: List[List[Document]],
        top_k: Optional[int] = None
    ) -> List[List[Document]]:
        """批量重排序"""
        results = []
        for query, documents in zip(queries, documents_list):
            ranked = self.rerank(query, documents, top_k)
            results.append(ranked)
        return results