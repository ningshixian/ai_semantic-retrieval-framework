"""
实体和特征抽取器抽象接口
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple


class BaseEntityExtractor(ABC):
    """实体抽取器基类"""

    @abstractmethod
    def extract(self, text: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        从文本中抽取实体

        Args:
            text: 输入文本

        Returns:
            实体字典，key为实体类型，value为实体列表
            每个实体包含: text, start, end, confidence等字段
        """
        pass

    @abstractmethod
    def batch_extract(self, texts: List[str]) -> List[Dict[str, List[Dict[str, Any]]]]:
        """批量抽取实体"""
        pass


class BaseIntentClassifier(ABC):
    """意图分类器基类"""

    @abstractmethod
    def classify(self, text: str) -> Dict[str, Any]:
        """
        分类文本意图

        Args:
            text: 输入文本

        Returns:
            包含意图标签、置信度等信息
        """
        pass

    @abstractmethod
    def batch_classify(self, texts: List[str]) -> List[Dict[str, Any]]:
        """批量分类"""
        pass


class BaseTextProcessor(ABC):
    """文本处理器基类"""

    @abstractmethod
    def clean(self, text: str) -> str:
        """清洗文本"""
        pass

    @abstractmethod
    def tokenize(self, text: str) -> List[str]:
        """分词"""
        pass

    @abstractmethod
    def normalize(self, text: str) -> str:
        """文本规范化"""
        pass

    @abstractmethod
    def extract_keywords(self, text: str, top_k: int = 10) -> List[Tuple[str, float]]:
        """提取关键词"""
        pass