"""
相似度计算接口
"""
from abc import ABC, abstractmethod
from typing import List, Tuple, Dict, Any
from dataclasses import dataclass


@dataclass
class SimilarityResult:
    """相似度计算结果"""
    text1: str
    text2: str
    score: float
    details: Dict[str, Any] = None


class BaseSimilarityCalculator(ABC):
    """相似度计算器基类"""

    @abstractmethod
    def calculate(self, text1: str, text2: str) -> SimilarityResult:
        """
        计算两个文本的相似度

        Args:
            text1: 第一个文本
            text2: 第二个文本

        Returns:
            相似度计算结果
        """
        pass

    @abstractmethod
    def batch_calculate(
        self,
        texts1: List[str],
        texts2: List[str]
    ) -> List[SimilarityResult]:
        """
        批量计算相似度

        Args:
            texts1: 第一个文本列表
            texts2: 第二个文本列表（长度必须与texts1相同）

        Returns:
            相似度计算结果列表
        """
        pass

    @abstractmethod
    def pairwise_calculate(
        self,
        texts: List[str]
    ) -> List[List[SimilarityResult]]:
        """
        计算文本列表中所有文本对之间的相似度

        Args:
            texts: 文本列表

        Returns:
            相似度矩阵（二维列表）
        """
        pass

    @abstractmethod
    def find_most_similar(
        self,
        query: str,
        candidates: List[str],
        top_k: int = 5
    ) -> List[Tuple[str, float]]:
        """
        在候选文本中查找与查询最相似的文本

        Args:
            query: 查询文本
            candidates: 候选文本列表
            top_k: 返回最相似的数量

        Returns:
            (文本, 相似度分数) 列表
        """
        pass