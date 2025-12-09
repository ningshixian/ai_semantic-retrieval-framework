"""
Mock相似度计算器
"""
import re
import random
from typing import List, Tuple, Dict, Any
from collections import Counter

from core.interfaces import BaseSimilarityCalculator, SimilarityResult


class MockSimilarityCalculator(BaseSimilarityCalculator):
    """Mock相似度计算器"""

    def __init__(self, seed: int = 42):
        self.seed = seed
        random.seed(seed)

    def _tokenize(self, text: str) -> List[str]:
        """分词"""
        # 简单分词：按非字母数字字符分割
        return re.findall(r'\w+', text.lower())

    def _jaccard_similarity(self, text1: str, text2: str) -> float:
        """Jaccard相似度"""
        tokens1 = set(self._tokenize(text1))
        tokens2 = set(self._tokenize(text2))

        if not tokens1 or not tokens2:
            return 0.0

        intersection = len(tokens1 & tokens2)
        union = len(tokens1 | tokens2)

        return intersection / union if union > 0 else 0.0

    def _cosine_similarity(self, text1: str, text2: str) -> float:
        """余弦相似度"""
        tokens1 = self._tokenize(text1)
        tokens2 = self._tokenize(text2)

        if not tokens1 or not tokens2:
            return 0.0

        # 构建词频向量
        vec1 = Counter(tokens1)
        vec2 = Counter(tokens2)

        # 计算点积
        dot_product = sum(vec1[word] * vec2[word] for word in set(vec1) & set(vec2))

        # 计算模长
        norm1 = sum(count ** 2 for count in vec1.values()) ** 0.5
        norm2 = sum(count ** 2 for count in vec2.values()) ** 0.5

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    def _levenshtein_similarity(self, text1: str, text2: str) -> float:
        """编辑距离相似度（简化版）"""
        # 简化实现：基于长度差异
        len1, len2 = len(text1), len(text2)
        max_len = max(len1, len2)

        if max_len == 0:
            return 1.0

        length_diff = abs(len1 - len2)
        length_similarity = 1 - (length_diff / max_len)

        # 添加一些随机性
        length_similarity += random.uniform(-0.1, 0.1)
        return max(0.0, min(1.0, length_similarity))

    def calculate(self, text1: str, text2: str) -> SimilarityResult:
        """计算两个文本的相似度"""
        # 计算多种相似度
        jaccard = self._jaccard_similarity(text1, text2)
        cosine = self._cosine_similarity(text1, text2)
        levenshtein = self._levenshtein_similarity(text1, text2)

        # 加权平均
        weights = {"jaccard": 0.3, "cosine": 0.5, "levenshtein": 0.2}
        final_score = (
            jaccard * weights["jaccard"] +
            cosine * weights["cosine"] +
            levenshtein * weights["levenshtein"]
        )

        # 添加一些随机性
        final_score += random.uniform(-0.05, 0.05)
        final_score = max(0.0, min(1.0, final_score))

        return SimilarityResult(
            text1=text1,
            text2=text2,
            score=final_score,
            details={
                "jaccard_similarity": jaccard,
                "cosine_similarity": cosine,
                "levenshtein_similarity": levenshtein,
                "weights": weights,
                "tokens1": self._tokenize(text1),
                "tokens2": self._tokenize(text2)
            }
        )

    def batch_calculate(
        self,
        texts1: List[str],
        texts2: List[str]
    ) -> List[SimilarityResult]:
        """批量计算相似度"""
        if len(texts1) != len(texts2):
            raise ValueError("texts1和texts2长度必须相同")

        results = []
        for text1, text2 in zip(texts1, texts2):
            result = self.calculate(text1, text2)
            results.append(result)

        return results

    def pairwise_calculate(
        self,
        texts: List[str]
    ) -> List[List[SimilarityResult]]:
        """计算文本列表中所有文本对之间的相似度"""
        n = len(texts)
        matrix = [[None for _ in range(n)] for _ in range(n)]

        for i in range(n):
            for j in range(i, n):
                if i == j:
                    # 对角线：文本与自身的相似度为1.0
                    result = SimilarityResult(
                        text1=texts[i],
                        text2=texts[i],
                        score=1.0,
                        details={"self_similarity": True}
                    )
                else:
                    result = self.calculate(texts[i], texts[j])

                matrix[i][j] = result
                matrix[j][i] = result  # 对称矩阵

        return matrix

    def find_most_similar(
        self,
        query: str,
        candidates: List[str],
        top_k: int = 5
    ) -> List[Tuple[str, float]]:
        """在候选文本中查找与查询最相似的文本"""
        if not candidates:
            return []

        # 计算所有相似度
        similarities = []
        for candidate in candidates:
            result = self.calculate(query, candidate)
            similarities.append((candidate, result.score))

        # 按相似度排序
        similarities.sort(key=lambda x: x[1], reverse=True)

        # 返回top_k个结果
        return similarities[:top_k]