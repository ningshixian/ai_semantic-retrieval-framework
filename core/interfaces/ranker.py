"""
排序器抽象接口
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any
from .retriever import Document


class BaseRanker(ABC):
    """排序器基类"""

    @abstractmethod
    def rerank(
        self,
        query: str,
        documents: List[Document],
        top_k: Optional[int] = None
    ) -> List[Document]:
        """
        对检索结果重排序

        Args:
            query: 查询文本
            documents: 待排序文档
            top_k: 返回结果数量（None表示返回全部）

        Returns:
            排序后的文档列表
        """
        pass

    @abstractmethod
    def compute_score(self, query: str, document: Document) -> float:
        """计算查询和文档的相似度分数"""
        pass

    @abstractmethod
    def batch_rerank(
        self,
        queries: List[str],
        documents_list: List[List[Document]],
        top_k: Optional[int] = None
    ) -> List[List[Document]]:
        """批量重排序"""
        pass