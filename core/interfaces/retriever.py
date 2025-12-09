"""
检索器抽象接口
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class SearchType(str, Enum):
    """搜索类型枚举"""
    SEMANTIC = "semantic"  # 语义搜索
    KEYWORD = "keyword"    # 关键词搜索
    HYBRID = "hybrid"      # 混合搜索


@dataclass
class Document:
    """文档数据类"""
    id: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    score: float = 0.0
    embedding: Optional[List[float]] = None
    sparse_vector: Optional[Dict[int, float]] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "content": self.content,
            "metadata": self.metadata,
            "score": self.score
        }


class BaseRetriever(ABC):
    """检索器基类"""

    @abstractmethod
    def search(
        self,
        query: str,
        top_k: int = 10,
        search_type: SearchType = SearchType.HYBRID,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """
        检索相似文档

        Args:
            query: 查询文本
            top_k: 返回结果数量
            search_type: 搜索类型
            filters: 过滤条件

        Returns:
            文档列表
        """
        pass

    @abstractmethod
    def add_documents(self, documents: List[Document]) -> None:
        """添加文档到索引"""
        pass

    @abstractmethod
    def delete_document(self, doc_id: str) -> bool:
        """删除文档"""
        pass

    @abstractmethod
    def update_document(self, doc_id: str, document: Document) -> bool:
        """更新文档"""
        pass

    @abstractmethod
    def get_document(self, doc_id: str) -> Optional[Document]:
        """获取单个文档"""
        pass

    @abstractmethod
    def clear(self) -> None:
        """清空索引"""
        pass

    @abstractmethod
    def get_stats(self) -> Dict[str, Any]:
        """获取索引统计信息"""
        pass


class BaseEmbedder(ABC):
    """向量编码器基类"""

    @abstractmethod
    def encode(self, texts: List[str]) -> List[List[float]]:
        """将文本编码为向量"""
        pass

    @abstractmethod
    def encode_query(self, query: str) -> List[float]:
        """编码查询文本"""
        pass

    @abstractmethod
    def get_dimension(self) -> int:
        """获取向量维度"""
        pass